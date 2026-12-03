import random
from django.db import models
from django.contrib.auth.models import User

class UserProfile(models.Model):
    PLATFORM_CHOICES = [
        ('PC', 'PC / Steam'),
        ('PS5', 'PlayStation 5'),
        ('XBOX', 'Xbox Series X/S'),
        ('CROSS', 'Кроссплатформа'),
    ]
    PRIVACY_CHOICES = [
        ('public', 'Виден всем'),
        ('friends', 'Только друзьям'),
        ('private', 'Скрыто (Только мне)'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    tag_id = models.CharField(max_length=20, blank=True, default='', db_index=True)
    is_pro = models.BooleanField(default=False)
    avatar_url = models.CharField(max_length=255, default='https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=150&auto=format&fit=crop&q=80')
    bio = models.TextField(blank=True, default='Игрок DuoQuest. Совместные рейды, ранговые матчи и кино-марафоны.')

    # In-game Economy & Currency
    coins = models.PositiveIntegerField(default=1500) # DuoCoins 🪙
    crystals = models.PositiveIntegerField(default=50) # Эфирные кристаллы 💎

    # Hall of Triumphs Customization
    hall_skin = models.CharField(max_length=30, default='gothic', choices=[
        ('gothic', 'Тёмный Мрамор (Классика)'),
        ('celestial', 'Звёздный Зал (Космос)'),
        ('cyberpunk', 'Кибер-Арена (Неон)'),
        ('imperial', 'Императорское Золото'),
    ])
    pedestal_skin = models.CharField(max_length=30, default='classic', choices=[
        ('classic', 'Классический мрамор'),
        ('obsidian', 'Тёмный обсидиан'),
        ('neon', 'Голографический пьедестал'),
        ('dragon', 'Драконье пламя'),
    ])
    particles_skin = models.CharField(max_length=30, default='gold', choices=[
        ('gold', 'Золотые искры'),
        ('soul_flame', 'Синее пламя душ'),
        ('cyber_matrix', 'Изумрудные глифы'),
    ])
    owned_shop_items = models.TextField(blank=True, default='hall_gothic,ped_classic,part_gold')

    def get_owned_shop_items(self):
        base = {'hall_gothic', 'ped_classic', 'part_gold'}
        raw = (self.owned_shop_items or '').split(',')
        return sorted(base | {k.strip() for k in raw if k.strip()})

    def add_owned_shop_item(self, item_key):
        items = set(self.get_owned_shop_items())
        items.add(item_key)
        self.owned_shop_items = ','.join(sorted(items))

    # Platform & Gaming accounts
    steam_connected = models.BooleanField(default=True)
    steam_id = models.CharField(max_length=50, blank=True, default='76561198000000001')
    has_cs_prime = models.BooleanField(default=True)
    discord_tag = models.CharField(max_length=50, blank=True, default='Player#0001')
    has_mic = models.BooleanField(default=True)
    platform = models.CharField(max_length=20, default='PC', choices=PLATFORM_CHOICES)
    game_status = models.CharField(max_length=100, default='В сети', blank=True)

    # Privacy Settings
    privacy_hall = models.CharField(max_length=20, default='public', choices=PRIVACY_CHOICES)
    privacy_invites = models.CharField(max_length=20, default='anyone', choices=[('anyone', 'Любой пользователь'), ('friends', 'Только друзья')])
    privacy_status = models.CharField(max_length=20, default='public', choices=[('public', 'Показывать текущую игру'), ('hidden', 'Скрывать активность')])
    privacy_library = models.CharField(max_length=20, default='public', choices=PRIVACY_CHOICES)

    def save(self, *args, **kwargs):
        if not self.tag_id:
            rand_code = ''.join([str(random.randint(0, 9)) for _ in range(4)])
            self.tag_id = f"DQ-{rand_code}"
            while UserProfile.objects.filter(tag_id=self.tag_id).exclude(pk=self.pk).exists():
                rand_code = ''.join([str(random.randint(0, 9)) for _ in range(4)])
                self.tag_id = f"DQ-{rand_code}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.username} ({self.tag_id}) [{self.coins} 🪙]"


class Friendship(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_friendships')
    friend = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_friendships')
    status = models.CharField(max_length=20, default='accepted', choices=[('pending', 'В ожидании'), ('accepted', 'Принято'), ('declined', 'Отклонено')])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'friend')

    def __str__(self):
        return f"{self.user.username} -> {self.friend.username} ({self.status})"


class MediaItem(models.Model):
    MEDIA_TYPES = [
        ('games', 'Игра'),
        ('movies', 'Фильм'),
        ('series', 'Сериал'),
    ]
    external_api_id = models.CharField(max_length=100, blank=True, default='')
    title = models.CharField(max_length=200, db_index=True)
    media_type = models.CharField(max_length=20, choices=MEDIA_TYPES, default='games', db_index=True)
    poster_url = models.URLField(max_length=500)
    duration_minutes = models.PositiveIntegerField(default=120)
    rating = models.FloatField(default=9.0, db_index=True)
    description = models.TextField(blank=True)
    genres = models.CharField(max_length=200, default='RPG / Action')
    release_year = models.PositiveIntegerField(default=2024, db_index=True)
    max_lobby_players = models.PositiveIntegerField(default=5)
    requires_prime = models.BooleanField(default=False)
    platforms = models.CharField(max_length=100, default='PC, PS5, Xbox')

    class Meta:
        indexes = [
            models.Index(fields=['media_type', '-rating'], name='idx_media_type_rating'),
            models.Index(fields=['release_year', '-rating'], name='idx_media_year_rating'),
        ]

    def __str__(self):
        return f"[{self.get_media_type_display()}] {self.title}"


class UserGameLibrary(models.Model):
    """Real user game library to verify game ownership in lobby"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='game_library')
    media_item = models.ForeignKey(MediaItem, on_delete=models.CASCADE, related_name='in_libraries')
    is_owned = models.BooleanField(default=True)
    hours_played = models.PositiveIntegerField(default=0)
    has_prime_license = models.BooleanField(default=True)

    class Meta:
        unique_together = ('user', 'media_item')

    def __str__(self):
        status = "Куплена" if self.is_owned else "Нет игры"
        return f"{self.user.username} - {self.media_item.title}: {status} ({self.hours_played}ч)"


class Room(models.Model):
    CONTENT_CHOICES = [
        ('all', 'Все категории'),
        ('games', 'Игры'),
        ('movies', 'Кино'),
        ('series', 'Сериал'),
    ]
    PRIVACY_CHOICES = [
        ('public', 'Открытое лобби'),
        ('friends', 'Только для друзей'),
        ('password', 'Защищено паролем'),
    ]
    code = models.CharField(max_length=10, unique=True)
    title = models.CharField(max_length=150, default='Ко-оп лобби DuoQuest')
    host = models.ForeignKey(User, on_delete=models.CASCADE, related_name='hosted_rooms')
    game_item = models.ForeignKey(MediaItem, null=True, blank=True, on_delete=models.SET_NULL, related_name='rooms')
    content_type = models.CharField(max_length=20, default='all', choices=CONTENT_CHOICES)
    max_players = models.PositiveIntegerField(default=5)
    privacy = models.CharField(max_length=20, default='public', choices=PRIVACY_CHOICES)
    password = models.CharField(max_length=50, blank=True, default='')
    game_mode = models.CharField(max_length=50, default='Рейтинг (Premier / Ranked)')
    req_prime = models.BooleanField(default=False)
    req_mic = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Room #{self.code}: {self.title} ({self.game_mode})"


class RoomMember(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='members')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='room_memberships')
    is_ready = models.BooleanField(default=True)
    is_in_voice = models.BooleanField(default=False)
    is_muted = models.BooleanField(default=False)
    is_deafened = models.BooleanField(default=False)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('room', 'user')

    def __str__(self):
        return f"{self.user.username} in Room {self.room.code}"


class Swipe(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='swipes')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='swipes')
    media_item = models.ForeignKey(MediaItem, on_delete=models.CASCADE, related_name='swipes')
    is_liked = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('room', 'user', 'media_item')

    def __str__(self):
        action = "Liked" if self.is_liked else "Passed"
        return f"{self.user.username} {action} {self.media_item.title} in {self.room.code}"


class Match(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='matches')
    media_item = models.ForeignKey(MediaItem, on_delete=models.CASCADE, related_name='matches')
    matched_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('room', 'media_item')

    def __str__(self):
        return f"Match: {self.media_item.title} in Room {self.room.code}"


class Trophy(models.Model):
    RARITY_CHOICES = [
        ('common', 'Обычный'),
        ('rare', 'Редкий'),
        ('epic', 'Эпический'),
        ('legendary', 'Легендарный'),
    ]
    TIER_CHOICES = [
        ('bronze', 'Бронза'),
        ('silver', 'Серебро'),
        ('gold', 'Золото'),
        ('platinum', 'Платина'),
    ]
    media_item = models.ForeignKey(MediaItem, on_delete=models.CASCADE, related_name='trophies')
    title = models.CharField(max_length=150)
    model_key = models.CharField(max_length=50, default='sword')
    icon_emoji = models.CharField(max_length=10, default="👑")
    rarity = models.CharField(max_length=20, choices=RARITY_CHOICES, default='epic')
    tier = models.CharField(max_length=20, choices=TIER_CHOICES, default='gold')
    condition_desc = models.CharField(max_length=255, default='Сыграть 100 часов в паре')
    required_value = models.PositiveIntegerField(default=100)
    current_value = models.PositiveIntegerField(default=0)
    lore = models.TextField(blank=True, default='Древний артефакт, полученный за триумфальное совместное прохождение.')

    def __str__(self):
        return f"[{self.get_tier_display()}] {self.icon_emoji} {self.title} ({self.media_item.title})"


class UserPedestal(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='pedestals')
    trophy = models.ForeignKey(Trophy, on_delete=models.CASCADE, related_name='user_pedestals')
    slot_index = models.PositiveSmallIntegerField()  # 1 to 12
    is_unlocked = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    review = models.TextField(blank=True, default='')

    class Meta:
        unique_together = ('user', 'slot_index')
        ordering = ['slot_index']

    def __str__(self):
        status = "Открыт" if self.is_unlocked else "Закрыт"
        return f"Слот #{self.slot_index} [{status}]: {self.trophy.title}"


class ShopItem(models.Model):
    CATEGORY_CHOICES = [
        ('hall_skin', 'Скин Зала'),
        ('pedestal_skin', 'Скин Пьедесталов'),
        ('particles_skin', 'Спецэффекты'),
        ('currency', 'Пополнение баланса'),
    ]
    item_key = models.CharField(max_length=50, unique=True)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES)
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    price_coins = models.PositiveIntegerField(default=0)
    price_crystals = models.PositiveIntegerField(default=0)
    icon_emoji = models.CharField(max_length=10, default='💎')
    badge = models.CharField(max_length=50, blank=True)

    def __str__(self):
        return f"{self.icon_emoji} {self.title} ({self.price_coins} 🪙)"
