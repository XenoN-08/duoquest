import json
import random
import string
from urllib.parse import urlencode
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from django.utils import timezone
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.conf import settings
from django.contrib.sessions.models import Session
from django.db.models import Q
from .models import (
    UserProfile, Friendship, Room, RoomMember,
    MediaItem, UserGameLibrary, Swipe, Match, Trophy, UserPedestal, ShopItem
)
from .forms import DuoQuestRegistrationForm, DuoQuestLoginForm


def serialize_user(user, viewer=None):
    profile, _ = UserProfile.objects.get_or_create(user=user)
    is_self = viewer and viewer.id == user.id

    # Privacy filtering
    show_status = is_self or profile.privacy_status == 'public'
    
    return {
        'id': user.id,
        'username': user.username,
        'email': user.email if is_self else '',
        'tag_id': profile.tag_id,
        'is_pro': profile.is_pro,
        'is_staff': user.is_staff or user.is_superuser,
        'avatar_url': profile.avatar_url,
        'bio': profile.bio,
        'coins': profile.coins,
        'crystals': profile.crystals,
        'hall_skin': profile.hall_skin,
        'pedestal_skin': profile.pedestal_skin,
        'particles_skin': profile.particles_skin,
        'owned_shop_items': profile.get_owned_shop_items(),
        'has_cs_prime': profile.has_cs_prime,
        'steam_connected': profile.steam_connected,
        'steam_id': profile.steam_id,
        'discord_tag': profile.discord_tag,
        'platform': profile.platform,
        'game_status': profile.game_status if show_status else 'В сети',
        'has_mic': profile.has_mic,
        'privacy_hall': profile.privacy_hall,
        'privacy_invites': profile.privacy_invites,
        'privacy_status': profile.privacy_status,
        'privacy_library': profile.privacy_library,
    }

def serialize_trophy(trophy):
    return {
        'id': trophy.id,
        'title': trophy.title,
        'model_key': trophy.model_key,
        'icon_emoji': trophy.icon_emoji,
        'rarity': trophy.rarity,
        'rarity_display': trophy.get_rarity_display(),
        'tier': trophy.tier,
        'tier_display': trophy.get_tier_display(),
        'condition_desc': trophy.condition_desc,
        'required_value': trophy.required_value,
        'current_value': trophy.current_value,
        'lore': trophy.lore,
        'media_title': trophy.media_item.title,
        'media_poster': trophy.media_item.poster_url,
    }

def serialize_media_item(item, user=None):
    trophies = [serialize_trophy(t) for t in item.trophies.all()]
    is_owned = True
    hours_played = 0
    if user:
        lib_entry = UserGameLibrary.objects.filter(user=user, media_item=item).first()
        if lib_entry:
            is_owned = lib_entry.is_owned
            hours_played = lib_entry.hours_played
        else:
            is_owned = False

    return {
        'id': item.id,
        'external_api_id': item.external_api_id,
        'title': item.title,
        'media_type': item.media_type,
        'media_type_display': item.get_media_type_display(),
        'poster_url': item.poster_url,
        'duration_minutes': item.duration_minutes,
        'rating': item.rating,
        'genres': item.genres,
        'release_year': item.release_year,
        'description': item.description,
        'max_lobby_players': item.max_lobby_players,
        'requires_prime': item.requires_prime,
        'platforms': item.platforms,
        'trophies': trophies,
        'is_owned': is_owned,
        'hours_played': hours_played,
        'primary_trophy': trophies[0] if trophies else None
    }

def serialize_room(room, current_user=None):
    members_qs = RoomMember.objects.filter(room=room).select_related('user__profile')
    members_data = []
    missing_game_users = []
    missing_prime_users = []

    for m in members_qs:
        u_data = serialize_user(m.user, current_user)
        user_swipes = Swipe.objects.filter(room=room, user=m.user).count()

        # Check real game ownership
        owns_game = True
        if room.game_item:
            lib_entry = UserGameLibrary.objects.filter(user=m.user, media_item=room.game_item).first()
            if not lib_entry or not lib_entry.is_owned:
                owns_game = False
                missing_game_users.append(m.user.username)

        # Check prime
        if room.req_prime and not u_data['has_cs_prime']:
            missing_prime_users.append(m.user.username)

        members_data.append({
            **u_data,
            'swipes_count': user_swipes,
            'is_host': m.user.id == room.host.id,
            'is_current': current_user and m.user.id == current_user.id,
            'owns_room_game': owns_game,
            'is_in_voice': m.is_in_voice,
            'is_muted': m.is_muted,
            'is_deafened': m.is_deafened
        })

    matches_qs = Match.objects.filter(room=room).select_related('media_item').order_by('-matched_at')
    matches_data = [{
        'id': match.id,
        'matched_at': match.matched_at.strftime('%H:%M:%S'),
        'media_item': serialize_media_item(match.media_item, current_user)
    } for match in matches_qs]

    return {
        'id': room.id,
        'code': room.code,
        'title': room.title,
        'content_type': room.content_type,
        'game_mode': room.game_mode,
        'privacy': room.privacy,
        'max_players': room.max_players,
        'current_players': len(members_data),
        'voice_count': sum(1 for mem in members_data if mem.get('is_in_voice')),
        'req_prime': room.req_prime,
        'req_mic': room.req_mic,
        'has_ownership_conflict': len(missing_game_users) > 0,
        'missing_game_users': missing_game_users,
        'has_prime_conflict': len(missing_prime_users) > 0,
        'missing_prime_users': missing_prime_users,
        'game_item': serialize_media_item(room.game_item, current_user) if room.game_item else None,
        'host': serialize_user(room.host, current_user),
        'members': members_data,
        'matches': matches_data,
        'matches_count': len(matches_data)
    }

def serialize_pedestal(ped):
    return {
        'id': ped.id,
        'slot_index': ped.slot_index,
        'is_unlocked': ped.is_unlocked,
        'completed_at': ped.completed_at.strftime('%d.%m.%Y') if ped.completed_at else None,
        'review': ped.review,
        'trophy': {
            **serialize_trophy(ped.trophy),
            'media_item': {
                'id': ped.trophy.media_item.id,
                'title': ped.trophy.media_item.title,
                'poster_url': ped.trophy.media_item.poster_url,
                'rating': ped.trophy.media_item.rating,
                'genres': ped.trophy.media_item.genres,
                'release_year': ped.trophy.media_item.release_year,
                'description': ped.trophy.media_item.description,
            }
        }
    }

def serialize_shop_item(item):
    return {
        'id': item.id,
        'item_key': item.item_key,
        'category': item.category,
        'title': item.title,
        'description': item.description,
        'price_coins': item.price_coins,
        'price_crystals': item.price_crystals,
        'icon_emoji': item.icon_emoji,
        'badge': item.badge
    }

def get_current_user(request):
    if request.user.is_authenticated:
        return request.user
    user_id = request.session.get('user_id')
    if user_id:
        u = User.objects.filter(id=user_id).first()
        if u:
            return u
    return None


def ensure_user_pedestals(user):
    """
    Ensures that 12 pedestals exist for the user.
    If not, populates them with the top trophies so the 3D Throne Hall is always populated.
    """
    if not user:
        return
    existing_count = UserPedestal.objects.filter(user=user).count()
    if existing_count < 12:
        all_trophies = list(Trophy.objects.all().order_by('id'))
        if all_trophies:
            existing_slots = set(UserPedestal.objects.filter(user=user).values_list('slot_index', flat=True))
            for slot in range(1, 13):
                if slot not in existing_slots:
                    trophy = all_trophies[(slot - 1) % len(all_trophies)]
                    # Slots unlocked for testing & rich visualization
                    is_unlocked = slot in [1, 2, 3, 4, 5, 7, 9, 11]
                    UserPedestal.objects.create(
                        user=user,
                        trophy=trophy,
                        slot_index=slot,
                        is_unlocked=is_unlocked,
                        completed_at=timezone.now() - timezone.timedelta(days=(13 - slot) * 2) if is_unlocked else None,
                        review=f"Трофей за {trophy.condition_desc}" if is_unlocked else ""
                    )


@login_required(login_url='/login/')
@ensure_csrf_cookie
def index(request):
    current_user = get_current_user(request)
    all_users = User.objects.all().order_by('id')
    
    if current_user:
        ensure_user_pedestals(current_user)

    default_room = Room.objects.filter(code='DQ-7701').first()
    if not default_room and current_user:
        cs2_item = MediaItem.objects.filter(external_api_id='cs2').first()
        default_room = Room.objects.create(
            code='DQ-7701',
            title='CS2: Full Stack Premier 15k+ ELO (Проверка Prime & Библиотеки)',
            host=current_user,
            game_item=cs2_item,
            content_type='games',
            max_players=5,
            req_prime=True,
            req_mic=True
        )
        RoomMember.objects.get_or_create(room=default_room, user=current_user)

    pedestals = UserPedestal.objects.filter(user=current_user).select_related('trophy__media_item').order_by('slot_index')
    serialized_pedestals = [serialize_pedestal(p) for p in pedestals]

    friends = Friendship.objects.filter(user=current_user, status='accepted').select_related('friend__profile')
    friends_data = [serialize_user(f.friend, current_user) for f in friends]

    all_media = MediaItem.objects.all().prefetch_related('trophies').order_by('-rating', 'title')
    serialized_media = [serialize_media_item(m, current_user) for m in all_media]
    featured_games = [m for m in serialized_media if m['media_type'] == 'games'][:12]
    featured_cinema = [m for m in serialized_media if m['media_type'] != 'games'][:12]

    all_rooms = Room.objects.all().order_by('-created_at')[:8]
    serialized_rooms = [serialize_room(r, current_user) for r in all_rooms]

    all_trophies = Trophy.objects.all().select_related('media_item').order_by('media_item__title', 'tier')
    serialized_trophies = [serialize_trophy(t) for t in all_trophies]

    shop_items = ShopItem.objects.all().order_by('category', 'price_coins')
    serialized_shop = [serialize_shop_item(s) for s in shop_items]

    # User library
    user_library = UserGameLibrary.objects.filter(user=current_user).select_related('media_item')
    serialized_library = [{
        'id': entry.media_item.id,
        'title': entry.media_item.title,
        'poster_url': entry.media_item.poster_url,
        'is_owned': entry.is_owned,
        'hours_played': entry.hours_played,
        'has_prime': entry.has_prime_license
    } for entry in user_library]

    context = {
        'current_user': serialize_user(current_user, current_user) if current_user else None,
        'all_users': [serialize_user(u, current_user) for u in all_users],
        'default_room_code': default_room.code if default_room else 'DQ-7701',
        'default_room': serialize_room(default_room, current_user) if default_room else None,
        'friends': friends_data,
        'rooms': serialized_rooms,
        'media_items': serialized_media,
        'featured_games': featured_games,
        'featured_cinema': featured_cinema,
        'total_media_count': len(serialized_media),
        'trophies': serialized_trophies,
        'shop_items': serialized_shop,
        'user_library': serialized_library,
        'pedestals_json': json.dumps(serialized_pedestals),
        'current_user_json': json.dumps(serialize_user(current_user, current_user)) if current_user else '{}',
        'friends_json': json.dumps(friends_data),
        'rooms_json': json.dumps(serialized_rooms),
        'media_json': json.dumps(serialized_media),
        'shop_json': json.dumps(serialized_shop),
        'library_json': json.dumps(serialized_library),
    }
    return render(request, 'core/index.html', context)


# --- AUTH & USER MANAGEMENT ---

@csrf_exempt
def api_auth_login(request):
    """Real authentication + provider login simulation"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get('username')
            password = data.get('password')
            provider = data.get('provider')

            if username and password:
                raw_login = username.strip()
                resolved_username = raw_login
                if '@' in raw_login:
                    matched = User.objects.filter(email__iexact=raw_login).first()
                    if matched:
                        resolved_username = matched.username
                else:
                    matched = User.objects.filter(username__iexact=raw_login).first()
                    if matched:
                        resolved_username = matched.username

                user = authenticate(request, username=resolved_username, password=password)
                if user is not None:
                    login(request, user)
                    request.session['user_id'] = user.id
                    return JsonResponse({'status': 'ok', 'user': serialize_user(user, user)})
                else:
                    return JsonResponse({'status': 'error', 'message': 'Неверный логин/email или пароль'}, status=401)
            elif provider:
                # OAuth mock (Steam, Google, Discord, Twitch)
                user = User.objects.filter(username__iexact=username or 'LordCommander').first()
                if not user:
                    user = User.objects.first()
                login(request, user)
                request.session['user_id'] = user.id
                return JsonResponse({'status': 'ok', 'user': serialize_user(user, user), 'provider': provider})

            return JsonResponse({'status': 'error', 'message': 'Укажите данные для входа'}, status=400)
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)


@csrf_exempt
def api_auth_register(request):
    """
    Standard user registration with secure password policy:
    - Minimum 8 characters
    - At least one numeric digit (0-9)
    - At least one letter
    - Password confirmation match
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get('username', '').strip()
            email = data.get('email', '').strip()
            password = data.get('password', '').strip()
            password_confirm = data.get('password_confirm', '').strip()

            if not username:
                return JsonResponse({'status': 'error', 'message': 'Введите имя пользователя'}, status=400)
            if len(username) < 3:
                return JsonResponse({'status': 'error', 'message': 'Имя пользователя должно содержать не менее 3 символов'}, status=400)

            if not password:
                return JsonResponse({'status': 'error', 'message': 'Введите пароль'}, status=400)

            # Password policy
            if len(password) < 8:
                return JsonResponse({'status': 'error', 'message': 'Пароль должен содержать минимум 8 символов'}, status=400)
            if not any(char.isdigit() for char in password):
                return JsonResponse({'status': 'error', 'message': 'Пароль должен содержать как минимум одну цифру (0-9)'}, status=400)
            if not any(char.isalpha() for char in password):
                return JsonResponse({'status': 'error', 'message': 'Пароль должен содержать как минимум одну букву'}, status=400)

            if password_confirm and password != password_confirm:
                return JsonResponse({'status': 'error', 'message': 'Пароли не совпадают'}, status=400)

            if User.objects.filter(username__iexact=username).exists():
                return JsonResponse({'status': 'error', 'message': 'Пользователь с таким именем уже существует'}, status=400)

            if email and User.objects.filter(email__iexact=email).exists():
                return JsonResponse({'status': 'error', 'message': 'Пользователь с такой электронной почтой уже зарегистрирован'}, status=400)

            user = User.objects.create_user(username=username, email=email, password=password)
            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.coins = 1500
            profile.crystals = 50
            profile.save()

            # Automatically populate 12 pedestals for the new user!
            ensure_user_pedestals(user)

            login(request, user)
            request.session['user_id'] = user.id
            return JsonResponse({'status': 'ok', 'user': serialize_user(user, user)})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)


@csrf_exempt
def api_auth_logout(request):
    logout(request)
    request.session.flush()
    if request.method == 'GET' or (
        request.headers.get('X-Requested-With') != 'XMLHttpRequest'
        and 'application/json' not in request.headers.get('Accept', '')
        and request.path.rstrip('/') == '/logout'
    ):
        return redirect('/login/')
    return JsonResponse({'status': 'ok', 'redirect_url': '/login/'})


# ==============================================================================
# DJANGO AUTHENTICATION VIEWS (ДЛЯ ОТЧЕТА И СТАНДАРТНОЙ АВТОРИЗАЦИИ DJANGO)
# ==============================================================================

class DuoQuestLoginView(LoginView):
    """
    4. Вход пользователя:
    Авторизация реализована через встроенный класс LoginView.
    Django проверяет учётные данные пользователя и создаёт сессию после успешного входа.
    """
    form_class = DuoQuestLoginForm
    template_name = 'core/login.html'
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        if self.request.user.is_authenticated:
            self.request.session['user_id'] = self.request.user.id
        return response

    def get_success_url(self):
        next_url = self.request.POST.get('next') or self.request.GET.get('next')
        if next_url and next_url.startswith('/'):
            return next_url
        return '/'


def register_view(request):
    """
    Регистрация пользователя на базе DuoQuestRegistrationForm.
    Сохраняет UserProfile (платформа, Discord-тег, стартовый баланс) и создаёт ссылку активации.
    """
    if request.method == 'POST':
        form = DuoQuestRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False
            user.save()

            profile, _ = UserProfile.objects.get_or_create(user=user)
            if form.cleaned_data.get('platform'):
                profile.platform = form.cleaned_data['platform']
            if form.cleaned_data.get('discord_tag'):
                profile.discord_tag = form.cleaned_data['discord_tag']
            profile.coins = 1500
            profile.crystals = 50
            profile.save()

            ensure_user_pedestals(user)

            # Генерация токена подтверждения email
            token = default_token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            activation_url = f"/activate/{uid}/{token}/"

            return render(request, 'core/activation_sent.html', {
                'user': user,
                'email': user.email,
                'activation_url': activation_url,
                'token': token
            })
    else:
        form = DuoQuestRegistrationForm()
    return render(request, 'core/register.html', {'form': form})


def activate_user_account(request, uidb64, token):
    """
    3. Активация пользователя:
    После регистрации аккаунт первоначально неактивен. Пользователю предоставляется ссылка подтверждения email.
    После проверки токена учётная запись активируется.
    """
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        user.is_active = True
        user.save()
        login(request, user)
        request.session['user_id'] = user.id
        return render(request, 'core/activation_success.html', {'user': user})
    else:
        return render(request, 'core/activation_invalid.html')


@login_required(login_url='/login/')
def profile_view(request):
    """
    5. Ограничение доступа к личному кабинету:
    Декоратор @login_required разрешает доступ к личному кабинету только авторизованным пользователям.
    При отсутствии авторизации Django перенаправляет пользователя на страницу входа.
    """
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    return render(request, 'core/profile.html', {
        'user': request.user,
        'profile': profile,
        'coins': profile.coins,
        'crystals': profile.crystals,
        'tag_id': profile.tag_id
    })


@login_required(login_url='/login/')
def room_delete_protected_view(request, code):
    """
    6. Защита управления объектом (комнатой / заказом):
    Управление лобби доступно только авторизованным пользователям.
    При выполнении действия дополнительно проверяется принадлежность комнаты текущему пользователю:
    только хост (создатель) может удалить или изменить лобби.
    Это не позволяет изменять или удалять чужие объекты.
    """
    room = get_object_or_404(Room, code=code)
    if room.host.id != request.user.id and not request.user.is_staff:
        if 'text/html' in request.headers.get('accept', ''):
            return render(request, 'core/forbidden_403.html', {'room': room, 'user': request.user}, status=403)
        return JsonResponse({
            'status': 'error',
            'message': 'Доступ запрещён: вы не являетесь владельцем этого лобби!'
        }, status=403, json_dumps_params={'ensure_ascii': False})

    room.delete()
    return JsonResponse({
        'status': 'ok',
        'message': f'Лобби #{code} успешно удалено создателем ({request.user.username})'
    })



@csrf_exempt
def api_switch_user(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user_id = data.get('user_id')
            user = User.objects.filter(id=user_id).first()
            if user:
                login(request, user)
                request.session['user_id'] = user.id
                return JsonResponse({'status': 'ok', 'user': serialize_user(user, user)})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)


@csrf_exempt
def api_toggle_pro(request):
    user = get_current_user(request)
    if not user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)
    if request.method == 'POST':
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.is_pro = not profile.is_pro
        profile.save()
        return JsonResponse({'status': 'ok', 'user': serialize_user(user, user)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)


@csrf_exempt
def api_toggle_prime(request):
    user = get_current_user(request)
    if not user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)
    if request.method == 'POST':
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.has_cs_prime = not profile.has_cs_prime
        profile.save()
        return JsonResponse({'status': 'ok', 'user': serialize_user(user, user)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)


@csrf_exempt
def api_set_theme(request):
    user = get_current_user(request)
    if not user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            theme = data.get('theme', 'gothic')
            if theme == 'default':
                theme = 'gothic'
            if theme not in ('gothic', 'celestial', 'cyberpunk', 'imperial'):
                return JsonResponse({'status': 'error', 'message': 'Неизвестная тема зала'}, status=400)
            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.hall_skin = theme
            profile.save()
            return JsonResponse({'status': 'ok', 'theme': theme, 'user': serialize_user(user, user)})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)


# --- USER SETTINGS & PRIVACY ---

@csrf_exempt
def api_update_profile(request):
    user = get_current_user(request)
    if not user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)

    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            profile, _ = UserProfile.objects.get_or_create(user=user)

            if 'username' in data and data['username'].strip():
                new_name = data['username'].strip()
                if not User.objects.filter(username__iexact=new_name).exclude(pk=user.pk).exists():
                    user.username = new_name
                    user.save()

            if 'avatar_url' in data:
                profile.avatar_url = data['avatar_url']
            if 'bio' in data:
                profile.bio = data['bio']
            if 'platform' in data:
                profile.platform = data['platform']
            if 'discord_tag' in data:
                profile.discord_tag = data['discord_tag']
            if 'steam_id' in data:
                profile.steam_id = data['steam_id']
            if 'has_mic' in data:
                profile.has_mic = bool(data['has_mic'])

            profile.save()
            return JsonResponse({'status': 'ok', 'user': serialize_user(user, user)})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)


@csrf_exempt
def api_update_privacy(request):
    user = get_current_user(request)
    if not user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)

    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            profile, _ = UserProfile.objects.get_or_create(user=user)

            if 'privacy_hall' in data:
                profile.privacy_hall = data['privacy_hall']
            if 'privacy_invites' in data:
                profile.privacy_invites = data['privacy_invites']
            if 'privacy_status' in data:
                profile.privacy_status = data['privacy_status']
            if 'privacy_library' in data:
                profile.privacy_library = data['privacy_library']

            profile.save()
            return JsonResponse({'status': 'ok', 'user': serialize_user(user, user)})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)


def api_user_library(request):
    user = get_current_user(request)
    if not user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)

    games = MediaItem.objects.filter(media_type='games').order_by('title')
    user_libs = {lib.media_item_id: lib for lib in UserGameLibrary.objects.filter(user=user)}

    library_items = []
    for g in games:
        lib = user_libs.get(g.id)
        library_items.append({
            'id': g.id,
            'title': g.title,
            'category': g.genres,
            'image_url': g.poster_url,
            'is_owned': lib.is_owned if lib else False,
            'hours_played': lib.hours_played if lib else 0,
            'has_prime_license': lib.has_prime_license if lib else False,
            'requires_prime': g.requires_prime,
            'steam_app_id': g.external_api_id
        })
    return JsonResponse({'library': library_items})


def api_toggle_game_ownership(request, media_id):
    """Toggle whether current user owns this game in library (protected by CSRF token via X-CSRFToken header)"""
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Method not allowed'}, status=405)

    user = get_current_user(request)
    if not user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)

    media = get_object_or_404(MediaItem, id=media_id)
    lib, _ = UserGameLibrary.objects.get_or_create(user=user, media_item=media)
    lib.is_owned = not lib.is_owned
    lib.save()

    return JsonResponse({
        'status': 'ok',
        'media_id': media.id,
        'title': media.title,
        'is_owned': lib.is_owned
    })


@csrf_exempt
def api_toggle_game_prime(request, media_id):
    """Toggle prime license for specific game in user's library"""
    user = get_current_user(request)
    if not user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)

    media = get_object_or_404(MediaItem, id=media_id)
    lib, _ = UserGameLibrary.objects.get_or_create(user=user, media_item=media)
    lib.has_prime_license = not lib.has_prime_license
    lib.save()

    return JsonResponse({
        'status': 'ok',
        'media_id': media.id,
        'title': media.title,
        'has_prime_license': lib.has_prime_license
    })


# --- SHOP & DONATIONS & HALL UPGRADES ---

def api_shop_items(request):
    items = ShopItem.objects.all().order_by('category', 'price_coins')
    return JsonResponse({'items': [serialize_shop_item(i) for i in items]})


@csrf_exempt
def api_buy_shop_item(request):
    user = get_current_user(request)
    if not user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)

    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            item_key = data.get('item_key')
            shop_item = get_object_or_404(ShopItem, item_key=item_key)
            profile, _ = UserProfile.objects.get_or_create(user=user)

            owned_items = set(profile.get_owned_shop_items())
            already_owned = (item_key in owned_items) or (shop_item.price_coins == 0 and shop_item.price_crystals == 0)

            spent_parts = []
            if not already_owned:
                # Check crystals requirement
                if shop_item.price_crystals > 0 and profile.crystals < shop_item.price_crystals:
                    return JsonResponse({
                        'status': 'error',
                        'message': f'Недостаточно кристаллов! Требуется {shop_item.price_crystals} 💎 (у вас {profile.crystals} 💎).'
                    }, status=400)

                # Check coins requirement
                if shop_item.price_coins > 0 and profile.coins < shop_item.price_coins:
                    return JsonResponse({
                        'status': 'error',
                        'message': f'Недостаточно DuoCoins! Требуется {shop_item.price_coins} 🪙 (у вас {profile.coins} 🪙).'
                    }, status=400)

                profile.crystals -= shop_item.price_crystals
                profile.coins -= shop_item.price_coins
                profile.add_owned_shop_item(item_key)
                if shop_item.price_coins > 0:
                    spent_parts.append(f'-{shop_item.price_coins} 🪙')
                if shop_item.price_crystals > 0:
                    spent_parts.append(f'-{shop_item.price_crystals} 💎')

            # Apply / equip upgrade
            if shop_item.category == 'hall_skin':
                skin = item_key.replace('hall_', '')
                profile.hall_skin = skin
            elif shop_item.category == 'pedestal_skin':
                skin = item_key.replace('ped_', '')
                profile.pedestal_skin = skin
            elif shop_item.category == 'particles_skin':
                skin = item_key.replace('part_', '')
                profile.particles_skin = skin

            profile.save()

            if already_owned:
                msg = f'Применено: {shop_item.title}'
                action = 'equipped'
            else:
                spent_str = f" ({', '.join(spent_parts)})" if spent_parts else ""
                msg = f'Куплено и применено: {shop_item.title}{spent_str}'
                action = 'purchased'

            return JsonResponse({
                'status': 'ok',
                'action': action,
                'message': msg,
                'coins': profile.coins,
                'crystals': profile.crystals,
                'hall_skin': profile.hall_skin,
                'pedestal_skin': profile.pedestal_skin,
                'particles_skin': profile.particles_skin,
                'owned_shop_items': profile.get_owned_shop_items(),
                'user': serialize_user(user, user)
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)


@csrf_exempt
def api_exchange_currency(request):
    """Exchange DuoCoins for Crystals or vice versa"""
    user = get_current_user(request)
    if not user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)

    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            direction = data.get('direction', 'coins_to_crystals')
            profile, _ = UserProfile.objects.get_or_create(user=user)

            if direction == 'coins_to_crystals':
                cost_coins = 500
                gain_crystals = 25
                if profile.coins < cost_coins:
                    return JsonResponse({'status': 'error', 'message': f'Недостаточно монет! Требуется {cost_coins} 🪙'}, status=400)
                profile.coins -= cost_coins
                profile.crystals += gain_crystals
                msg = f"Успешный обмен: -{cost_coins} 🪙 → +{gain_crystals} 💎"
            elif direction == 'crystals_to_coins':
                cost_crystals = 20
                gain_coins = 500
                if profile.crystals < cost_crystals:
                    return JsonResponse({'status': 'error', 'message': f'Недостаточно кристаллов! Требуется {cost_crystals} 💎'}, status=400)
                profile.crystals -= cost_crystals
                profile.coins += gain_coins
                msg = f"Успешный обмен: -{cost_crystals} 💎 → +{gain_coins} 🪙"
            else:
                return JsonResponse({'status': 'error', 'message': 'Неизвестное направление обмена'}, status=400)

            profile.save()
            return JsonResponse({
                'status': 'ok',
                'message': msg,
                'coins': profile.coins,
                'crystals': profile.crystals,
                'user': serialize_user(user, user)
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)


@csrf_exempt
def api_donate_topup(request):
    """Simulate currency pack purchase (Donation)"""
    user = get_current_user(request)
    if not user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)

    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            pack_key = data.get('pack_key', 'pack_starter')
            profile, _ = UserProfile.objects.get_or_create(user=user)

            added_coins = 500
            added_crystals = 0

            if pack_key == 'pack_hero':
                added_coins = 2500
                added_crystals = 50
            elif pack_key == 'pack_emperor':
                added_coins = 10000
                added_crystals = 300
                profile.is_pro = True
                for skin_key in ShopItem.objects.exclude(category='currency').values_list('item_key', flat=True):
                    profile.add_owned_shop_item(skin_key)

            profile.coins += added_coins
            profile.crystals += added_crystals
            profile.save()

            return JsonResponse({
                'status': 'ok',
                'message': f'Баланс успешно пополнен на +{added_coins} 🪙 и +{added_crystals} 💎!',
                'coins': profile.coins,
                'crystals': profile.crystals,
                'user': serialize_user(user, user)
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)


# --- ROOMS & SWIPING ---

def api_rooms_list(request):
    current_user = get_current_user(request)
    content_type = request.GET.get('type')
    rooms_qs = Room.objects.all().order_by('-created_at')
    if content_type and content_type != 'all':
        rooms_qs = rooms_qs.filter(content_type=content_type)
    return JsonResponse({'rooms': [serialize_room(r, current_user) for r in rooms_qs]})


@csrf_exempt
def api_create_room(request):
    user = get_current_user(request)
    if not user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body) if request.body else {}
            title = data.get('title', 'Ко-оп лобби DuoQuest').strip()
            content_type = data.get('content_type', 'all')
            game_id = data.get('game_id')
            max_players = int(data.get('max_players', 5))
            privacy = data.get('privacy', 'public')
            password = data.get('password', '').strip()
            game_mode = data.get('game_mode', 'Рейтинг Premier')
            req_prime = bool(data.get('req_prime', False))
            req_mic = bool(data.get('req_mic', False))

            game_item = MediaItem.objects.filter(id=game_id).first() if game_id else None

            code = "DQ-" + ''.join(random.choices(string.digits, k=4))
            while Room.objects.filter(code=code).exists():
                code = "DQ-" + ''.join(random.choices(string.digits, k=4))

            room = Room.objects.create(
                code=code,
                title=title,
                host=user,
                game_item=game_item,
                content_type=content_type,
                max_players=max_players,
                privacy=privacy,
                password=password,
                game_mode=game_mode,
                req_prime=req_prime,
                req_mic=req_mic
            )
            RoomMember.objects.create(room=room, user=user)

            return JsonResponse({'status': 'ok', 'room': serialize_room(room, user)})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)


@csrf_exempt
def api_join_room(request):
    user = get_current_user(request)
    if not user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            code = data.get('code', '').strip().upper()
            password = data.get('password', '').strip()
            room = Room.objects.filter(code__iexact=code).first()
            if not room:
                return JsonResponse({'status': 'error', 'message': f'Комната с кодом {code} не найдена'}, status=404)

            if room.privacy == 'password' and room.password and room.password != password:
                return JsonResponse({'status': 'error', 'message': 'Неверный пароль комнаты'}, status=403)

            if room.members.count() >= room.max_players and not room.members.filter(user=user).exists():
                return JsonResponse({'status': 'error', 'message': f'Лобби заполнено (макс. {room.max_players} игроков)'}, status=400)

            RoomMember.objects.get_or_create(room=room, user=user)

            # Check game ownership warning
            warning = None
            if room.game_item:
                owns = UserGameLibrary.objects.filter(user=user, media_item=room.game_item, is_owned=True).exists()
                if not owns:
                    warning = f"Внимание: У вас отсутствует игра {room.game_item.title} в библиотеке!"

            return JsonResponse({
                'status': 'ok',
                'room': serialize_room(room, user),
                'warning': warning
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)


@csrf_exempt
def api_invite_friend(request, code):
    user = get_current_user(request)
    if not user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)
    
    room = get_object_or_404(Room, code=code)
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            friend_id = data.get('friend_id')
            friend = get_object_or_404(User, id=friend_id)
            RoomMember.objects.get_or_create(room=room, user=friend)

            warning = None
            if room.game_item:
                owns = UserGameLibrary.objects.filter(user=friend, media_item=room.game_item, is_owned=True).exists()
                if not owns:
                    warning = f"Внимание: У игрока {friend.username} отсутствует игра {room.game_item.title} в библиотеке Steam!"

            return JsonResponse({
                'status': 'ok',
                'message': f'{friend.username} присоединился к лобби!',
                'member': serialize_user(friend, user),
                'warning': warning
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)


def api_room_status(request, code):
    room = get_object_or_404(Room, code=code)
    current_user = get_current_user(request)
    return JsonResponse({'room': serialize_room(room, current_user)})


def api_room_cards(request, code):
    room = get_object_or_404(Room, code=code)
    current_user = get_current_user(request)

    items_qs = MediaItem.objects.all().prefetch_related('trophies')
    if room.game_item:
        items_qs = list(items_qs.filter(id=room.game_item.id)) + list(items_qs.exclude(id=room.game_item.id))
    elif room.content_type in ['games', 'movies', 'series']:
        items_qs = items_qs.filter(media_type=room.content_type)

    swiped_ids = set()
    if current_user:
        swiped_ids = set(Swipe.objects.filter(room=room, user=current_user).values_list('media_item_id', flat=True))

    cards = []
    for item in items_qs:
        item_dict = serialize_media_item(item, current_user)
        item_dict['has_swiped'] = item.id in swiped_ids
        cards.append(item_dict)

    return JsonResponse({
        'cards': cards,
        'total': len(cards),
        'remaining': len([c for c in cards if not c['has_swiped']])
    })


@csrf_exempt
def api_room_swipe(request, code):
    room = get_object_or_404(Room, code=code)
    current_user = get_current_user(request)
    if not current_user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)

    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            media_id = data.get('media_item_id')
            is_liked = bool(data.get('is_liked', False))

            media_item = get_object_or_404(MediaItem, id=media_id)

            swipe, _ = Swipe.objects.update_or_create(
                room=room,
                user=current_user,
                media_item=media_item,
                defaults={'is_liked': is_liked}
            )

            is_match = False
            match_data = None

            if is_liked:
                other_likes = Swipe.objects.filter(
                    room=room,
                    media_item=media_item,
                    is_liked=True
                ).exclude(user=current_user)

                if other_likes.exists():
                    match, _ = Match.objects.get_or_create(
                        room=room,
                        media_item=media_item
                    )
                    is_match = True
                    match_data = {
                        'id': match.id,
                        'matched_at': match.matched_at.strftime('%H:%M:%S'),
                        'media_item': serialize_media_item(media_item, current_user),
                        'partners': [m.user.username for m in RoomMember.objects.filter(room=room).select_related('user')]
                    }

                    # Award coins for match!
                    profile, _ = UserProfile.objects.get_or_create(user=current_user)
                    profile.coins += 100
                    profile.save()

                    unlock_pedestal_for_match(current_user, media_item)

            return JsonResponse({
                'status': 'ok',
                'is_liked': is_liked,
                'is_match': is_match,
                'match': match_data
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)


def unlock_pedestal_for_match(user, media_item):
    trophies = media_item.trophies.all()
    if trophies.exists():
        for trophy in trophies:
            ped = UserPedestal.objects.filter(user=user, trophy=trophy).first()
            if ped and not ped.is_unlocked:
                ped.is_unlocked = True
                ped.completed_at = timezone.now()
                ped.review = f"Открыто за совместную игру! Тайтл {media_item.title}."
                ped.save()
                break


def api_get_pedestals(request):
    current_user = get_current_user(request)
    if not current_user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)

    ensure_user_pedestals(current_user)
    pedestals = UserPedestal.objects.filter(user=current_user).select_related('trophy__media_item').order_by('slot_index')
    return JsonResponse({'pedestals': [serialize_pedestal(p) for p in pedestals]})


@csrf_exempt
def api_toggle_pedestal(request, pedestal_id):
    current_user = get_current_user(request)
    if not current_user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)
    pedestal = get_object_or_404(UserPedestal, id=pedestal_id, user=current_user)

    if request.method == 'POST':
        data = json.loads(request.body) if request.body else {}
        use_crystals = data.get('use_crystals', False)
        profile, _ = UserProfile.objects.get_or_create(user=current_user)

        if not pedestal.is_unlocked and use_crystals:
            cost = 15
            if profile.crystals < cost:
                return JsonResponse({'status': 'error', 'message': f'Недостаточно кристаллов! Требуется {cost} 💎'}, status=400)
            profile.crystals -= cost
            profile.save()

        pedestal.is_unlocked = not pedestal.is_unlocked
        if pedestal.is_unlocked and not pedestal.completed_at:
            pedestal.completed_at = timezone.now()
            pedestal.review = "Трофей разблокирован в 3D Зале Трофеев!"
        pedestal.save()
        return JsonResponse({
            'status': 'ok',
            'pedestal': serialize_pedestal(pedestal),
            'crystals': profile.crystals,
            'user': serialize_user(current_user, current_user)
        })

    return JsonResponse({'pedestal': serialize_pedestal(pedestal)})


def api_trophies_list(request):
    all_trophies = Trophy.objects.all().select_related('media_item').order_by('media_item__title', 'tier')
    return JsonResponse({'trophies': [serialize_trophy(t) for t in all_trophies]})


def api_friends(request):
    user = get_current_user(request)
    if not user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)
    
    friends = Friendship.objects.filter(user=user, status='accepted').select_related('friend__profile')
    return JsonResponse({'friends': [serialize_user(f.friend, user) for f in friends]})


def api_search_friends(request):
    q = request.GET.get('q', '').strip()
    if not q:
        return JsonResponse({'users': []})

    current_user = get_current_user(request)
    matched_profiles = UserProfile.objects.filter(
        Q(tag_id__iexact=q) |
        Q(tag_id__icontains=q) |
        Q(user__username__icontains=q) |
        Q(discord_tag__icontains=q)
    ).exclude(user=current_user).select_related('user')[:10]

    friend_ids = set()
    if current_user:
        friend_ids = set(Friendship.objects.filter(user=current_user).values_list('friend_id', flat=True))

    results = []
    for p in matched_profiles:
        results.append({
            **serialize_user(p.user, current_user),
            'is_friend': p.user.id in friend_ids
        })

    return JsonResponse({'users': results})


@csrf_exempt
def api_add_friend(request):
    user = get_current_user(request)
    if not user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)

    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            target_id = data.get('target_user_id')
            tag_id = data.get('tag_id')

            if target_id:
                target_user = User.objects.filter(id=target_id).first()
            elif tag_id:
                profile = UserProfile.objects.filter(tag_id__iexact=tag_id).first()
                target_user = profile.user if profile else None
            else:
                return JsonResponse({'status': 'error', 'message': 'Не указан пользователь'}, status=400)

            if not target_user:
                return JsonResponse({'status': 'error', 'message': 'Пользователь не найден'}, status=404)

            Friendship.objects.get_or_create(user=user, friend=target_user, defaults={'status': 'accepted'})
            Friendship.objects.get_or_create(user=target_user, friend=user, defaults={'status': 'accepted'})

            return JsonResponse({'status': 'ok', 'message': f'{target_user.username} добавлен в друзья!', 'friend': serialize_user(target_user, user)})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)


# ==============================================================================
# CRUD ОПЕРАЦИИ ЧЕРЕЗ DJANGO ORM (CREATE, READ, UPDATE, DELETE)
# ==============================================================================

@login_required(login_url='/login/')
def crud_page(request):
    """
    Отдельная веб-страница панели управления CRUD через Django ORM.
    Демонстрация работы ORM для отчёта и преподавателя:
    - Create: MediaItem.objects.create(...)
    - Read: MediaItem.objects.all(), filter(), get()
    - Update: instance.save() / update()
    - Delete: instance.delete()
    """
    current_user = get_current_user(request)
    media_items = MediaItem.objects.all().prefetch_related('trophies').order_by('-id')
    rooms = Room.objects.all().order_by('-created_at')
    trophies = Trophy.objects.all().select_related('media_item').order_by('-id')[:50]

    context = {
        'current_user': serialize_user(current_user, current_user) if current_user else None,
        'media_items': [serialize_media_item(m, current_user) for m in media_items],
        'media_count': media_items.count(),
        'games_count': media_items.filter(media_type='games').count(),
        'movies_count': media_items.filter(media_type='movies').count(),
        'series_count': media_items.filter(media_type='series').count(),
        'rooms_count': rooms.count(),
        'trophies_count': Trophy.objects.count(),
        'users_count': User.objects.count(),
        'rooms': [serialize_room(r, current_user) for r in rooms],
        'trophies': [serialize_trophy(t) for t in trophies],
        'media_json': json.dumps([serialize_media_item(m, current_user) for m in media_items]),
    }
    return render(request, 'core/crud.html', context)


# ==============================================================================
# ЛАБОРАТОРНАЯ РАБОТА (ЛЕКЦИЯ 10): ОТОБРАЖЕНИЕ, ПОИСК, ФИЛЬТРАЦИЯ, СОРТИРОВКА И ПАГИНАЦИЯ
# ==============================================================================

# Белый список разрешённых полей сортировки (защита от произвольных строк в order_by).
# Каждое правило включает вторичный ключ 'id' для стабильного порядка записей при пагинации.
ALLOWED_MEDIA_SORTS = {
    'title': ('title', 'id'),
    '-title': ('-title', 'id'),
    'rating': ('rating', 'id'),
    '-rating': ('-rating', 'id'),
    'release_year': ('release_year', 'id'),
    '-release_year': ('-release_year', 'id'),
    'year': ('release_year', 'id'),
    '-year': ('-release_year', 'id'),
    'duration_minutes': ('duration_minutes', 'id'),
    '-duration_minutes': ('-duration_minutes', 'id'),
    'duration': ('duration_minutes', 'id'),
    '-duration': ('-duration_minutes', 'id'),
    'max_lobby_players': ('max_lobby_players', 'id'),
    '-max_lobby_players': ('-max_lobby_players', 'id'),
    'players': ('max_lobby_players', 'id'),
    '-players': ('-max_lobby_players', 'id'),
    'id': ('id',),
    '-id': ('-id',),
}


def filter_and_sort_media_queryset(params, default_sort='title'):
    """
    Построение отложенного запроса (QuerySet) для модели MediaItem:
    1. Поиск по подстроке без учёта регистра (Q + icontains по нескольким полям).
    2. Фильтрация по категории (media_type, requires_prime) и диапазону (gte / lte).
    3. Безопасная сортировка по разрешённому списку полей со стабильным порядком (вторичный ключ id).
    Запрос формируется цепочкой и выполняется в СУБД только при выводе / пагинации.
    """
    q = params.get('q', '').strip()
    media_type = params.get('type', '').strip()
    prime_filter = params.get('prime', '').strip().lower()
    min_rating_raw = params.get('min_rating', '').strip()
    max_rating_raw = params.get('max_rating', '').strip()
    min_year_raw = params.get('min_year', '').strip()
    max_year_raw = params.get('max_year', '').strip()
    min_players_raw = params.get('min_players', '').strip()
    sort_raw = params.get('sort', default_sort).strip() or default_sort

    items_qs = MediaItem.objects.all().prefetch_related('trophies')
    orm_chain = ["MediaItem.objects.all()"]

    # 1. Поиск по тексту (Q-объекты и icontains по нескольким полям)
    if q:
        items_qs = items_qs.filter(
            Q(title__icontains=q) |
            Q(genres__icontains=q) |
            Q(description__icontains=q) |
            Q(platforms__icontains=q)
        )
        orm_chain.append(
            f'.filter(Q(title__icontains="{q}") | Q(genres__icontains="{q}") | '
            f'Q(description__icontains="{q}") | Q(platforms__icontains="{q}"))'
        )

    # 2. Фильтрация по категории (тип медиа)
    if media_type in {'games', 'movies', 'series'}:
        items_qs = items_qs.filter(media_type=media_type)
        orm_chain.append(f'.filter(media_type="{media_type}")')
    else:
        media_type = ''

    # 3. Фильтрация по статусу Prime
    if prime_filter in {'yes', 'true', '1'}:
        items_qs = items_qs.filter(requires_prime=True)
        orm_chain.append('.filter(requires_prime=True)')
        prime_filter = 'yes'
    elif prime_filter in {'no', 'false', '0'}:
        items_qs = items_qs.filter(requires_prime=False)
        orm_chain.append('.filter(requires_prime=False)')
        prime_filter = 'no'
    else:
        prime_filter = ''

    # 4. Фильтрация по диапазону рейтинга (rating__gte, rating__lte)
    min_rating = None
    if min_rating_raw:
        try:
            min_rating = max(0.0, min(10.0, float(min_rating_raw.replace(',', '.'))))
            items_qs = items_qs.filter(rating__gte=min_rating)
            orm_chain.append(f'.filter(rating__gte={min_rating})')
        except ValueError:
            min_rating = None

    max_rating = None
    if max_rating_raw:
        try:
            max_rating = max(0.0, min(10.0, float(max_rating_raw.replace(',', '.'))))
            items_qs = items_qs.filter(rating__lte=max_rating)
            orm_chain.append(f'.filter(rating__lte={max_rating})')
        except ValueError:
            max_rating = None

    # 5. Фильтрация по диапазону года выпуска (release_year__gte, release_year__lte)
    min_year = None
    if min_year_raw:
        try:
            min_year = int(min_year_raw)
            items_qs = items_qs.filter(release_year__gte=min_year)
            orm_chain.append(f'.filter(release_year__gte={min_year})')
        except ValueError:
            min_year = None

    max_year = None
    if max_year_raw:
        try:
            max_year = int(max_year_raw)
            items_qs = items_qs.filter(release_year__lte=max_year)
            orm_chain.append(f'.filter(release_year__lte={max_year})')
        except ValueError:
            max_year = None

    # 6. Фильтрация по минимальному числу игроков в ко-оп лобби
    min_players = None
    if min_players_raw:
        try:
            min_players = max(1, int(min_players_raw))
            items_qs = items_qs.filter(max_lobby_players__gte=min_players)
            orm_chain.append(f'.filter(max_lobby_players__gte={min_players})')
        except ValueError:
            min_players = None

    # 7. Безопасная сортировка по белому списку ALLOWED_MEDIA_SORTS
    if sort_raw in ALLOWED_MEDIA_SORTS:
        effective_sort = sort_raw
        order_fields = ALLOWED_MEDIA_SORTS[sort_raw]
    else:
        effective_sort = default_sort if default_sort in ALLOWED_MEDIA_SORTS else 'title'
        order_fields = ALLOWED_MEDIA_SORTS[effective_sort]

    items_qs = items_qs.order_by(*order_fields)
    order_args_str = ', '.join(f'"{f}"' for f in order_fields)
    orm_chain.append(f'.order_by({order_args_str})')

    cleaned_filters = {
        'q': q,
        'type': media_type,
        'prime': prime_filter,
        'min_rating': min_rating if min_rating is not None else '',
        'max_rating': max_rating if max_rating is not None else '',
        'min_year': min_year if min_year is not None else '',
        'max_year': max_year if max_year is not None else '',
        'min_players': min_players if min_players is not None else '',
        'sort': effective_sort,
    }

    return items_qs, cleaned_filters, ''.join(orm_chain)


@login_required(login_url='/login/')
@ensure_csrf_cookie
def catalog_list_view(request):
    """
    Контроллер страницы каталога с поиском, фильтрацией, сортировкой и пагинацией (Лекция 10):
    - Принимает параметры через GET-запрос в адресной строке (?q=...&type=...&min_rating=...&sort=...&page=...).
    - Выполняет фильтрацию и сортировку на стороне БД через отложенный QuerySet.
    - Разбивает результат на страницы с помощью django.core.paginator.Paginator.
    - Формирует строки параметров для сохранения фильтров при переходе между страницами.
    """
    current_user = get_current_user(request)
    total_all = MediaItem.objects.count()

    # Построение QuerySet с условиями поиска, фильтрации и сортировки
    items_qs, filters, orm_query_str = filter_and_sort_media_queryset(request.GET, default_sort='title')

    # Проверка границ размера страницы (по умолчанию 6, минимум 1, максимум 50)
    size_raw = request.GET.get('size', '6').strip()
    try:
        page_size = int(size_raw)
        page_size = max(1, min(50, page_size))
    except ValueError:
        page_size = 6

    view_mode = request.GET.get('view', 'table').strip()
    if view_mode not in {'table', 'cards'}:
        view_mode = 'table'

    # Пагинация через стандартный Paginator Django (с проверкой нижней границы page >= 1)
    paginator = Paginator(items_qs, page_size)
    page_raw = request.GET.get('page', '1')
    try:
        page_num = int(page_raw)
        if page_num < 1:
            page_num = 1
    except (ValueError, TypeError):
        page_num = 1
    page_obj = paginator.get_page(page_num)

    # Сгенерированный SQL-запрос для наглядной демонстрации работы ORM в БД
    try:
        sql_query_str = str(items_qs.query)
    except Exception:
        sql_query_str = "SELECT * FROM core_mediaitem WHERE ... ORDER BY ..."

    # Сохранение всех текущих параметров (кроме page) для ссылок пагинации
    query_params_no_page = {}
    for k, v in filters.items():
        if v != '' and v is not None:
            query_params_no_page[k] = v
    if page_size != 6:
        query_params_no_page['size'] = page_size
    if view_mode != 'table':
        query_params_no_page['view'] = view_mode

    base_query_string = urlencode(query_params_no_page)

    # Параметры без sort и page (для кликабельных заголовков сортировки в таблице)
    query_params_no_sort = {k: v for k, v in query_params_no_page.items() if k != 'sort'}
    sort_query_string = urlencode(query_params_no_sort)

    # Подсчёт активных фильтров
    active_filters_count = sum(
        1 for k in ('q', 'type', 'prime', 'min_rating', 'max_rating', 'min_year', 'max_year', 'min_players')
        if filters.get(k) not in ('', None)
    )

    owned_ids = set()
    if current_user:
        owned_ids = set(
            UserGameLibrary.objects.filter(user=current_user, is_owned=True).values_list('media_item_id', flat=True)
        )

    # Если запрос асинхронный (AJAX / Fetch без перезагрузки страницы), возвращаем JSON-данные
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.GET.get('format') == 'json':
        serialized_items = [serialize_media_item(item, current_user) for item in page_obj.object_list]
        return JsonResponse({
            'status': 'ok',
            'items': serialized_items,
            'total_all': total_all,
            'total_filtered': paginator.count,
            'page': page_obj.number,
            'num_pages': paginator.num_pages,
            'page_size': page_size,
            'start_index': page_obj.start_index() if paginator.count > 0 else 0,
            'end_index': page_obj.end_index() if paginator.count > 0 else 0,
            'has_previous': page_obj.has_previous(),
            'has_next': page_obj.has_next(),
            'previous_page_number': page_obj.previous_page_number() if page_obj.has_previous() else None,
            'next_page_number': page_obj.next_page_number() if page_obj.has_next() else None,
            'page_range': list(paginator.page_range),
            'filters': filters,
            'view_mode': view_mode,
            'base_query_string': base_query_string,
            'sort_query_string': sort_query_string,
            'active_filters_count': active_filters_count,
        })

    context = {
        'current_user': serialize_user(current_user, current_user) if current_user else None,
        'page_obj': page_obj,
        'paginator': paginator,
        'total_all': total_all,
        'total_filtered': paginator.count,
        'owned_ids': owned_ids,
        'q': filters['q'],
        'selected_type': filters['type'],
        'selected_prime': filters['prime'],
        'min_rating': filters['min_rating'],
        'max_rating': filters['max_rating'],
        'min_year': filters['min_year'],
        'max_year': filters['max_year'],
        'min_players': filters['min_players'],
        'sort': filters['sort'],
        'page_size': page_size,
        'view_mode': view_mode,
        'base_query_string': base_query_string,
        'sort_query_string': sort_query_string,
        'orm_query_str': f"{orm_query_str} -> Paginator(qs, {page_size}).get_page({page_obj.number})",
        'sql_query_str': sql_query_str,
        'active_filters_count': active_filters_count,
    }
    return render(request, 'core/catalog.html', context)


@csrf_exempt
def api_media_list(request):
    """
    CRUD + Поиск, Фильтрация, Сортировка и Пагинация MediaItem:
    - READ (GET): Поддерживает ?q=, ?type=, ?prime=, ?min_rating=, ?max_rating=,
                  ?min_year=, ?max_year=, ?min_players=, ?sort=, ?page=, ?size=
    - CREATE (POST): MediaItem.objects.create(...)
    """
    current_user = get_current_user(request)

    if request.method == 'GET':
        items_qs, filters, orm_query_str = filter_and_sort_media_queryset(request.GET, default_sort='-id')
        total_filtered = items_qs.count()

        # Опциональная пагинация в API (если передан параметр page или size)
        page_param = request.GET.get('page')
        size_param = request.GET.get('size')
        pagination_meta = None

        if page_param or size_param:
            try:
                page_size = max(1, min(50, int(size_param or 6)))
            except ValueError:
                page_size = 6
            try:
                page_num = max(1, int(page_param or 1))
            except ValueError:
                page_num = 1
            paginator = Paginator(items_qs, page_size)
            page_obj = paginator.get_page(page_num)
            serialized = [serialize_media_item(item, current_user) for item in page_obj.object_list]
            pagination_meta = {
                'page': page_obj.number,
                'page_size': page_size,
                'total_pages': paginator.num_pages,
                'total_items': paginator.count,
                'has_next': page_obj.has_next(),
                'has_previous': page_obj.has_previous(),
                'next_page': page_obj.next_page_number() if page_obj.has_next() else None,
                'previous_page': page_obj.previous_page_number() if page_obj.has_previous() else None,
            }
        else:
            serialized = [serialize_media_item(item, current_user) for item in items_qs]

        return JsonResponse({
            'status': 'ok',
            'count': len(serialized),
            'total_filtered': total_filtered,
            'filters': filters,
            'pagination': pagination_meta,
            'items': serialized,
            'orm_query': orm_query_str
        })

    elif request.method == 'POST':
        if not current_user:
            return JsonResponse({'status': 'error', 'message': 'Требуется авторизация'}, status=401)
        # Django ORM: CREATE
        try:
            data = json.loads(request.body.decode('utf-8')) if request.body else {}
            title = data.get('title', '').strip()
            if not title:
                return JsonResponse({'status': 'error', 'message': 'Поле "Название" обязательно для заполнения'}, status=400)

            media_type = data.get('media_type', 'games')
            if media_type not in ['games', 'movies', 'series']:
                media_type = 'games'

            default_posters = {
                'games': 'https://images.unsplash.com/photo-1542751371-adc38448a05e?w=800&auto=format&fit=crop&q=80',
                'movies': 'https://images.unsplash.com/photo-1536440136628-849c177e76a1?w=800&auto=format&fit=crop&q=80',
                'series': 'https://images.unsplash.com/photo-1574375927938-d5a98e8ffe85?w=800&auto=format&fit=crop&q=80'
            }
            poster_url = data.get('poster_url', '').strip() or default_posters.get(media_type)

            try:
                rating = float(data.get('rating', 8.5))
            except (ValueError, TypeError):
                return JsonResponse({'status': 'error', 'message': 'Рейтинг должен быть числом от 0 до 10'}, status=400)
            if rating < 0.0 or rating > 10.0:
                return JsonResponse({'status': 'error', 'message': 'Рейтинг должен находиться в диапазоне от 0 до 10'}, status=400)

            try:
                duration_minutes = int(data.get('duration_minutes', 120))
            except (ValueError, TypeError):
                return JsonResponse({'status': 'error', 'message': 'Длительность должна быть целым положительным числом'}, status=400)
            if duration_minutes <= 0:
                return JsonResponse({'status': 'error', 'message': 'Длительность должна быть больше 0 минут'}, status=400)

            try:
                release_year = int(data.get('release_year', timezone.now().year))
            except (ValueError, TypeError):
                release_year = 2024

            try:
                max_lobby_players = int(data.get('max_lobby_players', 5 if media_type == 'games' else 2))
            except (ValueError, TypeError):
                max_lobby_players = 5

            requires_prime = bool(data.get('requires_prime', False))
            description = data.get('description', '').strip() or f'Увлекательный тайтл ({title}) в каталоге DuoQuest.'
            genres = data.get('genres', '').strip() or ('RPG / Action' if media_type == 'games' else 'Sci-Fi / Драма')
            platforms = data.get('platforms', '').strip() or ('PC, PS5, Xbox' if media_type == 'games' else 'Кинопоиск, Netflix')
            external_api_id = data.get('external_api_id', '').strip()

            # Django ORM: Create call
            item = MediaItem.objects.create(
                title=title,
                media_type=media_type,
                poster_url=poster_url,
                rating=rating,
                duration_minutes=duration_minutes,
                description=description,
                genres=genres,
                release_year=release_year,
                max_lobby_players=max_lobby_players,
                requires_prime=requires_prime,
                platforms=platforms,
                external_api_id=external_api_id
            )

            # Automatically create 2 trophies via ORM for the new title (satisfying DuoQuest 2-trophy system)
            auto_trophies = data.get('auto_trophies', True)
            if auto_trophies:
                Trophy.objects.create(
                    media_item=item,
                    title=f"Первопроходец: {title[:30]}",
                    model_key="sword" if media_type == 'games' else "orb",
                    icon_emoji="👑",
                    rarity="rare",
                    tier="gold",
                    condition_desc=f"Сыграть или посмотреть {title} вместе с друзьями",
                    required_value=1,
                    lore=f"Памятная награда за совместное прохождение {title}."
                )
                Trophy.objects.create(
                    media_item=item,
                    title=f"Мастер: {title[:30]}",
                    model_key="cup" if media_type == 'games' else "crown",
                    icon_emoji="🏆",
                    rarity="legendary",
                    tier="platinum",
                    condition_desc=f"Провести 50 часов в {title}",
                    required_value=50,
                    lore=f"Платиновый триумф истинного ценителя {title}."
                )

            # If it's a game, add it to the user's library as well
            if current_user and media_type == 'games':
                UserGameLibrary.objects.get_or_create(
                    user=current_user,
                    media_item=item,
                    defaults={'is_owned': True, 'hours_played': 0, 'has_prime_license': requires_prime}
                )

            return JsonResponse({
                'status': 'ok',
                'message': f'Тайтл "{item.title}" успешно создан через Django ORM (MediaItem.objects.create)',
                'item': serialize_media_item(item, current_user),
                'orm_operation': 'CREATE: MediaItem.objects.create(...)'
            }, status=201)
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)

    return JsonResponse({'status': 'error', 'message': 'Method not allowed'}, status=405)


@csrf_exempt
def api_media_detail(request, item_id):
    """
    CRUD MediaItem:
    - READ DETAIL (GET): get_object_or_404(MediaItem, id=item_id)
    - UPDATE (PUT/PATCH/POST with _method='PUT' or url ends in /update/): instance.save()
    - DELETE (DELETE/POST with _method='DELETE' or url ends in /delete/): instance.delete()
    """
    current_user = get_current_user(request)
    item = get_object_or_404(MediaItem, id=item_id)

    is_delete = request.method == 'DELETE'
    is_update = request.method in ['PUT', 'PATCH']

    data = {}
    if request.body:
        try:
            data = json.loads(request.body.decode('utf-8'))
        except Exception:
            data = {}

    if request.method == 'POST':
        action = data.get('_method', '').upper() or request.POST.get('_method', '').upper()
        if action == 'DELETE' or request.path.rstrip('/').endswith('/delete'):
            is_delete = True
        elif action in ['PUT', 'PATCH'] or request.path.rstrip('/').endswith('/update') or data:
            is_update = True

    if is_delete:
        if not current_user:
            return JsonResponse({'status': 'error', 'message': 'Требуется авторизация'}, status=401)
        # Django ORM: DELETE
        title = item.title
        item.delete()
        return JsonResponse({
            'status': 'ok',
            'message': f'Элемент "{title}" успешно удалён из базы данных через Django ORM (instance.delete)',
            'orm_operation': f'DELETE: MediaItem.objects.filter(id={item_id}).delete()'
        })

    elif is_update:
        if not current_user:
            return JsonResponse({'status': 'error', 'message': 'Требуется авторизация'}, status=401)
        # Django ORM: UPDATE
        try:
            if 'title' in data and data['title'].strip():
                item.title = data['title'].strip()
            if 'media_type' in data and data['media_type'] in ['games', 'movies', 'series']:
                item.media_type = data['media_type']
            if 'poster_url' in data and data['poster_url'].strip():
                item.poster_url = data['poster_url'].strip()
            if 'rating' in data:
                try:
                    item.rating = max(0.0, min(10.0, float(data['rating'])))
                except (ValueError, TypeError):
                    pass
            if 'duration_minutes' in data:
                try:
                    item.duration_minutes = max(1, int(data['duration_minutes']))
                except (ValueError, TypeError):
                    pass
            if 'release_year' in data:
                try:
                    item.release_year = int(data['release_year'])
                except (ValueError, TypeError):
                    pass
            if 'max_lobby_players' in data:
                try:
                    item.max_lobby_players = max(1, int(data['max_lobby_players']))
                except (ValueError, TypeError):
                    pass
            if 'requires_prime' in data:
                item.requires_prime = bool(data['requires_prime'])
            if 'description' in data:
                item.description = data['description']
            if 'genres' in data and data['genres'].strip():
                item.genres = data['genres'].strip()
            if 'platforms' in data and data['platforms'].strip():
                item.platforms = data['platforms'].strip()
            if 'external_api_id' in data:
                item.external_api_id = data['external_api_id'].strip()

            # Django ORM save call
            item.save()

            return JsonResponse({
                'status': 'ok',
                'message': f'Элемент "{item.title}" успешно обновлён через Django ORM (instance.save)',
                'item': serialize_media_item(item, current_user),
                'orm_operation': f'UPDATE: item = MediaItem.objects.get(id={item_id}); item.save()'
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)

    elif request.method == 'GET':
        # Django ORM: READ DETAIL
        return JsonResponse({
            'status': 'ok',
            'item': serialize_media_item(item, current_user),
            'orm_operation': f'READ: MediaItem.objects.get(id={item_id})'
        })

    return JsonResponse({'status': 'error', 'message': 'Method not allowed'}, status=405)


@csrf_exempt
def api_update_room(request, code):
    """
    CRUD Room: UPDATE via Django ORM (room.save())
    """
    user = get_current_user(request)
    if not user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)

    room = get_object_or_404(Room, code=code)
    if room.host.id != user.id and not (user.is_staff or user.is_superuser):
        return JsonResponse({'status': 'error', 'message': 'Только создатель лобби может изменять параметры'}, status=403)

    if request.method in ['POST', 'PUT', 'PATCH']:
        try:
            data = json.loads(request.body.decode('utf-8')) if request.body else {}
            if 'title' in data and data['title'].strip():
                room.title = data['title'].strip()
            if 'game_mode' in data and data['game_mode'].strip():
                room.game_mode = data['game_mode'].strip()
            if 'max_players' in data:
                try:
                    room.max_players = max(2, min(16, int(data['max_players'])))
                except (ValueError, TypeError):
                    pass
            if 'privacy' in data and data['privacy'] in ['public', 'friends', 'password']:
                room.privacy = data['privacy']
            if 'password' in data:
                room.password = data['password'].strip()
            if 'req_prime' in data:
                room.req_prime = bool(data['req_prime'])
            if 'req_mic' in data:
                room.req_mic = bool(data['req_mic'])
            if 'content_type' in data:
                room.content_type = data['content_type']
            if 'game_id' in data:
                game_id = data['game_id']
                room.game_item = MediaItem.objects.filter(id=game_id).first() if game_id else None

            # Django ORM: Save update
            room.save()
            return JsonResponse({
                'status': 'ok',
                'message': f'Лобби {room.code} обновлено через Django ORM',
                'room': serialize_room(room, user),
                'orm_operation': f'UPDATE: room.save() in Room.objects.get(code="{code}")'
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)

    return JsonResponse({'status': 'error', 'message': 'Method not allowed'}, status=405)


@csrf_exempt
def api_delete_room(request, code):
    """
    CRUD Room: DELETE via Django ORM (room.delete())
    """
    user = get_current_user(request)
    if not user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)

    room = get_object_or_404(Room, code=code)
    if room.host.id != user.id and not (user.is_staff or user.is_superuser):
        return JsonResponse({'status': 'error', 'message': 'Только создатель лобби может распустить его'}, status=403)

    if request.method in ['POST', 'DELETE']:
        deleted_code = room.code
        # Django ORM: Delete
        room.delete()
        return JsonResponse({
            'status': 'ok',
            'message': f'Лобби #{deleted_code} успешно распущено и удалено через Django ORM',
            'orm_operation': f'DELETE: Room.objects.filter(code="{deleted_code}").delete()'
        })

    return JsonResponse({'status': 'error', 'message': 'Method not allowed'}, status=405)


@csrf_exempt
def api_trophy_create(request):
    """
    CRUD Trophy: CREATE via Django ORM (Trophy.objects.create(...))
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body.decode('utf-8')) if request.body else {}
            media_id = data.get('media_item_id')
            media_item = get_object_or_404(MediaItem, id=media_id)
            title = data.get('title', '').strip() or f'Достижение {media_item.title}'
            tier = data.get('tier', 'gold')
            rarity = data.get('rarity', 'epic')
            icon_emoji = data.get('icon_emoji', '🏆')
            condition_desc = data.get('condition_desc', 'Завершить совместное испытание')
            lore = data.get('lore', 'Легендарный артефакт зала славы DuoQuest.')
            required_value = int(data.get('required_value', 10))

            # Django ORM: Create
            trophy = Trophy.objects.create(
                media_item=media_item,
                title=title,
                tier=tier,
                rarity=rarity,
                icon_emoji=icon_emoji,
                condition_desc=condition_desc,
                lore=lore,
                required_value=required_value
            )
            return JsonResponse({
                'status': 'ok',
                'trophy': serialize_trophy(trophy),
                'orm_operation': 'CREATE: Trophy.objects.create(...)'
            }, status=201)
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'}, status=405)


@csrf_exempt
def api_trophy_detail(request, trophy_id):
    """
    CRUD Trophy: UPDATE and DELETE via Django ORM
    """
    trophy = get_object_or_404(Trophy, id=trophy_id)

    is_delete = request.method == 'DELETE'
    is_update = request.method in ['PUT', 'PATCH']

    data = {}
    if request.body:
        try:
            data = json.loads(request.body.decode('utf-8'))
        except Exception:
            data = {}

    if request.method == 'POST':
        action = data.get('_method', '').upper()
        if action == 'DELETE' or request.path.rstrip('/').endswith('/delete'):
            is_delete = True
        else:
            is_update = True

    if is_delete:
        trophy_title = trophy.title
        trophy.delete()
        return JsonResponse({
            'status': 'ok',
            'message': f'Трофей "{trophy_title}" удалён через Django ORM',
            'orm_operation': f'DELETE: Trophy.objects.filter(id={trophy_id}).delete()'
        })
    elif is_update:
        if 'title' in data and data['title'].strip(): trophy.title = data['title'].strip()
        if 'tier' in data: trophy.tier = data['tier']
        if 'rarity' in data: trophy.rarity = data['rarity']
        if 'icon_emoji' in data: trophy.icon_emoji = data['icon_emoji']
        if 'condition_desc' in data: trophy.condition_desc = data['condition_desc']
        if 'lore' in data: trophy.lore = data['lore']
        trophy.save()
        return JsonResponse({
            'status': 'ok',
            'trophy': serialize_trophy(trophy),
            'orm_operation': f'UPDATE: trophy.save() for id={trophy_id}'
        })

    return JsonResponse({'status': 'ok', 'trophy': serialize_trophy(trophy)})


@csrf_exempt
def api_voice_toggle(request, code):
    """
    Co-op Voice Chat Room Controller:
    - Join/Leave voice channel
    - Toggle mute (microphone)
    - Toggle deafen (headset)
    - Sync active speakers
    """
    user = get_current_user(request)
    if not user:
        return JsonResponse({'status': 'error', 'message': 'Not logged in'}, status=401)

    room = get_object_or_404(Room, code__iexact=code)
    member, _ = RoomMember.objects.get_or_create(room=room, user=user)

    if request.method == 'POST':
        try:
            data = json.loads(request.body) if request.body else {}
            action = data.get('action', 'toggle_voice')

            if action == 'join':
                member.is_in_voice = True
            elif action == 'leave':
                member.is_in_voice = False
            elif action == 'toggle_voice':
                member.is_in_voice = not member.is_in_voice
            elif action == 'toggle_mute':
                member.is_muted = not member.is_muted
            elif action == 'toggle_deafen':
                member.is_deafened = not member.is_deafened
                if member.is_deafened:
                    member.is_muted = True

            member.save()

            voice_members = RoomMember.objects.filter(room=room, is_in_voice=True).select_related('user__profile')
            v_data = [{
                'id': vm.user.id,
                'username': vm.user.username,
                'avatar_url': vm.user.profile.avatar_url,
                'tag_id': vm.user.profile.tag_id,
                'is_muted': vm.is_muted,
                'is_deafened': vm.is_deafened,
                'is_current': vm.user.id == user.id,
                'ping_ms': random.randint(14, 28)
            } for vm in voice_members]

            return JsonResponse({
                'status': 'ok',
                'is_in_voice': member.is_in_voice,
                'is_muted': member.is_muted,
                'is_deafened': member.is_deafened,
                'voice_members': v_data,
                'voice_count': len(v_data)
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)

    voice_members = RoomMember.objects.filter(room=room, is_in_voice=True).select_related('user__profile')
    v_data = [{
        'id': vm.user.id,
        'username': vm.user.username,
        'avatar_url': vm.user.profile.avatar_url,
        'tag_id': vm.user.profile.tag_id,
        'is_muted': vm.is_muted,
        'is_deafened': vm.is_deafened,
        'is_current': vm.user.id == user.id,
        'ping_ms': 18
    } for vm in voice_members]

    return JsonResponse({
        'status': 'ok',
        'is_in_voice': member.is_in_voice,
        'is_muted': member.is_muted,
        'is_deafened': member.is_deafened,
        'voice_members': v_data,
        'voice_count': len(v_data)
    })


def project_guide(request):
    """Interactive complete Project Guide & Architecture Documentation"""
    return render(request, 'core/project_guide.html')


# ==============================================================================
# ЛАБОРАТОРНАЯ РАБОТА: Работа с Session и Cookies в Django
# ==============================================================================

def session_cookies_dashboard(request):
    """
    Интерактивный дашборд лабораторной работы по Session и Cookies в Django.
    Демонстрирует:
    1. Чтение и запись сессионных данных (счетчик визитов, временные метки).
    2. Хранение списков и структур данных в сессии с request.session.modified = True.
    3. Чтение и установку HTTP Cookies (тема оформления, согласие с правилами).
    4. Анализ хранения сессии в таблице django_session и декодирование сессионных данных.
    """
    # 1. Чтение и инкремент счетчика посещений в объекте request.session
    visits = request.session.get('visit_count', 0) + 1
    request.session['visit_count'] = visits

    # Фиксация времени визита
    now_str = timezone.now().strftime('%Y-%m-%d %H:%M:%S UTC')
    request.session['last_visit'] = now_str
    if 'first_visit' not in request.session:
        request.session['first_visit'] = now_str

    # 2. Инициализация сессионного списка недавно просмотренных игр (если отсутствует)
    if 'recently_viewed_games' not in request.session:
        request.session['recently_viewed_games'] = [
            {'id': 1, 'title': 'Cyberpunk 2077: Phantom Liberty', 'genre': 'Sci-Fi RPG', 'timestamp': now_str},
            {'id': 2, 'title': 'Counter-Strike 2', 'genre': 'Tactical FPS', 'timestamp': now_str}
        ]

    # 3. Чтение Cookies из входящего HTTP-запроса через request.COOKIES
    theme = request.COOKIES.get('dq_theme', 'cyberpunk')
    cookie_consent = request.COOKIES.get('cookie_consent', 'not_set')
    catalog_view = request.COOKIES.get('catalog_view_mode', 'grid')

    # Формирование списка всех переданных браузером cookies для наглядности
    cookies_list = []
    for k, v in request.COOKIES.items():
        cookies_list.append({
            'name': k,
            'value': v,
            'is_session': (k == getattr(settings, 'SESSION_COOKIE_NAME', 'duoquest_sessionid')),
            'is_csrf': (k == 'csrftoken')
        })

    # 4. Проверка и сохранение ключа сессии
    if not request.session.session_key:
        request.session.save()
    session_key = request.session.session_key

    # 5. Извлечение записи из базы данных (таблица django_session) через Django ORM
    db_session = Session.objects.filter(session_key=session_key).first()
    raw_session_data = db_session.session_data if db_session else 'Сессия ещё не синхронизирована с БД'
    decoded_session_data = db_session.get_decoded() if db_session else dict(request.session)
    expire_date = db_session.expire_date if db_session else None

    # Определение возраста и параметров сессии
    expiry_age = request.session.get_expiry_age()
    expire_at_close = request.session.get_expire_at_browser_close()

    context = {
        'visits': visits,
        'first_visit': request.session.get('first_visit'),
        'last_visit': request.session.get('last_visit'),
        'recently_viewed_games': request.session.get('recently_viewed_games', []),
        'theme': theme,
        'cookie_consent': cookie_consent,
        'catalog_view': catalog_view,
        'cookies_list': cookies_list,
        'session_key': session_key,
        'session_data_dict': dict(request.session),
        'raw_session_data': raw_session_data,
        'decoded_session_data': decoded_session_data,
        'expire_date': expire_date,
        'expiry_age': expiry_age,
        'expire_at_close': expire_at_close,
        'session_engine': getattr(settings, 'SESSION_ENGINE', 'django.contrib.sessions.backends.db'),
        'session_cookie_name': getattr(settings, 'SESSION_COOKIE_NAME', 'duoquest_sessionid'),
        'session_cookie_age': getattr(settings, 'SESSION_COOKIE_AGE', 1209600),
        'session_cookie_httponly': getattr(settings, 'SESSION_COOKIE_HTTPONLY', True),
        'session_cookie_samesite': getattr(settings, 'SESSION_COOKIE_SAMESITE', 'Lax'),
    }

    response = render(request, 'core/sessions_cookies.html', context)

    # Если cookie темы еще не установлена, устанавливаем тему по умолчанию через response.set_cookie
    if 'dq_theme' not in request.COOKIES:
        response.set_cookie(
            key='dq_theme',
            value='cyberpunk',
            max_age=30 * 86400,
            httponly=False,
            samesite='Lax'
        )

    return response


@csrf_exempt
def api_set_cookie_view(request):
    """
    API: Установка клиентской Cookie через объект HttpResponse (response.set_cookie).
    Параметры: key, value, max_age, httponly, samesite.
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Требуется POST-запрос'}, status=405)

    try:
        data = json.loads(request.body) if request.body else request.POST
        key = data.get('key', '').strip()
        value = data.get('value', '').strip()
        max_age = int(data.get('max_age', 86400 * 14))  # 14 дней по умолчанию
        httponly = bool(data.get('httponly', False))
        samesite = data.get('samesite', 'Lax')

        if not key:
            return JsonResponse({'status': 'error', 'message': 'Имя cookie обязательно для заполнения'}, status=400)

        response = JsonResponse({
            'status': 'ok',
            'message': f'Cookie "{key}" успешно установлена со значением "{value}"',
            'cookie': {
                'key': key,
                'value': value,
                'max_age': max_age,
                'httponly': httponly,
                'samesite': samesite
            }
        })

        # Установка Cookie с защитными флагами
        response.set_cookie(
            key=key,
            value=value,
            max_age=max_age,
            httponly=httponly,
            samesite=samesite
        )
        return response

    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=400)


@csrf_exempt
def api_delete_cookie_view(request):
    """
    API: Удаление клиентской Cookie через объект HttpResponse (response.delete_cookie).
    Параметры: key.
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Требуется POST-запрос'}, status=405)

    try:
        data = json.loads(request.body) if request.body else request.POST
        key = data.get('key', '').strip()

        if not key:
            return JsonResponse({'status': 'error', 'message': 'Имя cookie обязательно для удаления'}, status=400)

        response = JsonResponse({
            'status': 'ok',
            'message': f'Cookie "{key}" успешно удалена клиенту'
        })

        # Удаление Cookie
        response.delete_cookie(key)
        return response

    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=400)


@csrf_exempt
def api_session_action_view(request):
    """
    API: Управление жизненным циклом и данными сессии (request.session):
    - increment_visits: увеличение счетчика
    - reset_visits: сброс счетчика
    - add_recent_game: добавление в список с request.session.modified = True
    - clear_recent_games: удаление отдельного ключа из сессии
    - set_expiry: настройка времени жизни сессии
    - flush_session: полный сброс сессии через request.session.flush()
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Требуется POST-запрос'}, status=405)

    try:
        data = json.loads(request.body) if request.body else request.POST
        action = data.get('action')

        if action == 'increment_visits':
            # Чтение и запись простого значения
            request.session['visit_count'] = request.session.get('visit_count', 0) + 1
            msg = f"Счётчик посещений увеличен до {request.session['visit_count']}"

        elif action == 'reset_visits':
            # Сброс значения
            request.session['visit_count'] = 0
            msg = "Счётчик посещений сброшен на 0"

        elif action == 'add_recent_game':
            # Работа со сложной изменяемой структурой (списком)
            game_title = data.get('title', 'Cyberpunk 2077')
            game_genre = data.get('genre', 'RPG')
            recent_list = request.session.get('recently_viewed_games', [])

            new_entry = {
                'id': len(recent_list) + 1,
                'title': game_title,
                'genre': game_genre,
                'timestamp': timezone.now().strftime('%H:%M:%S')
            }
            recent_list.insert(0, new_entry)
            # Ограничиваем список последними 5 элементами
            request.session['recently_viewed_games'] = recent_list[:5]

            # ВАЖНО: Django не отслеживает мутации внутри существующих объектов (списков/словарей),
            # поэтому необходимо явно сообщить движку сессий об изменении:
            request.session.modified = True
            msg = f'Игра "{game_title}" добавлена в список недавних просмотров (request.session.modified = True)'

        elif action == 'clear_recent_games':
            # Удаление отдельного ключа из словаря сессии
            request.session.pop('recently_viewed_games', None)
            msg = "Ключ 'recently_viewed_games' успешно удален из сессии"

        elif action == 'set_expiry':
            # Управление временем жизни сессии
            mode = data.get('mode', 'default')
            if mode == 'browser_close':
                request.session.set_expiry(0)  # Сессия истекает при закрытии браузера
                msg = "Срок жизни сессии установлен: до закрытия браузера (request.session.set_expiry(0))"
            elif mode == 'one_hour':
                request.session.set_expiry(3600)  # 1 час (3600 сек)
                msg = "Срок жизни сессии установлен: 1 час (request.session.set_expiry(3600))"
            elif mode == 'two_weeks':
                request.session.set_expiry(1209600)  # 14 дней
                msg = "Срок жизни сессии установлен: 14 дней (request.session.set_expiry(1209600))"
            else:
                request.session.set_expiry(None)  # По умолчанию из settings.SESSION_COOKIE_AGE
                msg = "Срок жизни сброшен к системному значению SESSION_COOKIE_AGE"

        elif action == 'flush_session':
            # Полное уничтожение сессии: удаляет запись из базы данных и очищает sessionid cookie
            request.session.flush()
            return JsonResponse({
                'status': 'ok',
                'action': 'flush_session',
                'message': 'Сессия полностью сброшена методом request.session.flush() (запись в БД удалена, sessionid очищен)',
                'session_key': request.session.session_key,
                'session_data': dict(request.session)
            })

        else:
            return JsonResponse({'status': 'error', 'message': f'Неизвестное действие: {action}'}, status=400)

        # Сохранение сессии в БД
        request.session.save()
        session_key = request.session.session_key
        db_session = Session.objects.filter(session_key=session_key).first()

        return JsonResponse({
            'status': 'ok',
            'action': action,
            'message': msg,
            'session_key': session_key,
            'session_data': dict(request.session),
            'raw_db_data': db_session.session_data if db_session else '',
            'decoded_db_data': db_session.get_decoded() if db_session else dict(request.session),
            'expiry_age': request.session.get_expiry_age(),
            'expire_at_close': request.session.get_expire_at_browser_close(),
        })

    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=400)

