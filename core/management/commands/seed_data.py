from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from core.models import (
    UserProfile, Friendship, Room, RoomMember,
    MediaItem, UserGameLibrary, Swipe, Match, Trophy, UserPedestal, ShopItem
)
from .catalog_extra_data import EXTRA_MEDIA_ITEMS

class Command(BaseCommand):
    help = 'Seeds database with real games, libraries, shop upgrades, and privacy settings'

    def handle(self, *args, **options):
        self.stdout.write("Seeding DuoQuest v2.0 with game ownership, currency, and shop items...")

        # 1. Users with balance, settings, and library
        users_data = [
            {
                'username': 'LordCommander',
                'email': 'commander@duoquest.io',
                'tag_id': 'DQ-1337',
                'is_pro': True,
                'avatar': 'https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=150&auto=format&fit=crop&q=80',
                'coins': 2400,
                'crystals': 120,
                'hall_skin': 'gothic',
                'has_cs_prime': True,
                'steam_id': '76561198012345678',
                'discord_tag': 'LordCommander#7777',
                'platform': 'PC',
                'game_status': 'В CS2 (Premier 17.5k ELO)',
                'bio': 'Капитан команды. Играем тактические шутеры и хардкорные RPG.',
                'privacy_hall': 'public',
                'privacy_invites': 'anyone',
                'privacy_status': 'public',
                'privacy_library': 'public',
            },
            {
                'username': 'CyberValkyrie',
                'email': 'valkyrie@duoquest.io',
                'tag_id': 'DQ-2077',
                'is_pro': True,
                'avatar': 'https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=150&auto=format&fit=crop&q=80',
                'coins': 1800,
                'crystals': 80,
                'hall_skin': 'cyberpunk',
                'has_cs_prime': False, # NO PRIME - for verification!
                'steam_id': '76561198087654321',
                'discord_tag': 'Valkyrie#1337',
                'platform': 'PC',
                'game_status': 'В меню Baldur\'s Gate 3',
                'bio': 'Киберпанк эстетика, сюжетные игры и ночные стримы.',
                'privacy_hall': 'public',
                'privacy_invites': 'friends',
                'privacy_status': 'public',
                'privacy_library': 'friends',
            },
            {
                'username': 'PixelKnight',
                'email': 'knight@duoquest.io',
                'tag_id': 'DQ-4040',
                'is_pro': False,
                'avatar': 'https://images.unsplash.com/photo-1570295999919-56ceb5ecca61?w=150&auto=format&fit=crop&q=80',
                'coins': 850,
                'crystals': 20,
                'hall_skin': 'gothic',
                'has_cs_prime': True,
                'steam_id': '76561198044444444',
                'discord_tag': 'PixelKnight#2024',
                'platform': 'PC',
                'game_status': 'В лобби Helldivers 2',
                'bio': 'За Супер-Землю! Демократия сама себя не защитит.',
                'privacy_hall': 'friends',
                'privacy_invites': 'anyone',
                'privacy_status': 'public',
                'privacy_library': 'public',
            },
            {
                'username': 'CinemaGeek',
                'email': 'cinema@duoquest.io',
                'tag_id': 'DQ-9999',
                'is_pro': False,
                'avatar': 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150&auto=format&fit=crop&q=80',
                'coins': 500,
                'crystals': 10,
                'hall_skin': 'gothic',
                'has_cs_prime': False,
                'steam_id': '76561198099999999',
                'discord_tag': 'CinemaGeek#0042',
                'platform': 'PS5',
                'game_status': 'Смотрит Дюну 2',
                'bio': 'Киноман, ценитель IMAX и музыки Циммера.',
                'privacy_hall': 'public',
                'privacy_invites': 'friends',
                'privacy_status': 'hidden',
                'privacy_library': 'private',
            },
        ]

        user_objs = {}
        for udata in users_data:
            u, created = User.objects.get_or_create(username=udata['username'], defaults={'email': udata['email']})
            u.is_active = True
            u.set_password('duoquest123')
            u.save()

            profile, _ = UserProfile.objects.get_or_create(user=u)
            profile.tag_id = udata['tag_id']
            profile.is_pro = udata['is_pro']
            profile.avatar_url = udata['avatar']
            profile.coins = udata['coins']
            profile.crystals = udata['crystals']
            profile.hall_skin = udata['hall_skin']
            profile.has_cs_prime = udata['has_cs_prime']
            profile.steam_id = udata['steam_id']
            profile.discord_tag = udata['discord_tag']
            profile.platform = udata['platform']
            profile.game_status = udata['game_status']
            profile.bio = udata['bio']
            profile.privacy_hall = udata['privacy_hall']
            profile.privacy_invites = udata['privacy_invites']
            profile.privacy_status = udata['privacy_status']
            profile.privacy_library = udata['privacy_library']
            profile.save()
            user_objs[udata['username']] = u

        main_user = user_objs['LordCommander']
        valk_user = user_objs['CyberValkyrie']

        # 2. Friendships
        for f_name in ['CyberValkyrie', 'PixelKnight', 'CinemaGeek']:
            Friendship.objects.get_or_create(user=main_user, friend=user_objs[f_name], defaults={'status': 'accepted'})
            Friendship.objects.get_or_create(user=user_objs[f_name], friend=main_user, defaults={'status': 'accepted'})

        # 3. Real Media Items with 2 Trophies each
        media_list = [
            {
                'external_api_id': 'cs2',
                'title': 'Counter-Strike 2 (CS2)',
                'media_type': 'games',
                'poster_url': 'https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/730/header.jpg',
                'rating': 9.2,
                'duration_minutes': 45,
                'genres': 'Тактический Шутер / Киберспорт',
                'release_year': 2023,
                'max_lobby_players': 5,
                'requires_prime': True,
                'platforms': 'PC (Steam)',
                'description': 'Культовый тактический шутер 5v5. Требует CS2 Prime статус для соревновательных матчей Premier.',
                'trophies': [
                    {
                        'title': 'Рекрут Тактики',
                        'tier': 'silver',
                        'rarity': 'rare',
                        'icon_emoji': '🎯',
                        'model_key': 'shield',
                        'condition_desc': 'Сыграть 10 соревновательных матчей в лобби',
                        'required_value': 10,
                        'current_value': 10,
                        'lore': 'Выдается за слаженную командную игру на Mirage и Inferno.',
                        'is_unlocked': True
                    },
                    {
                        'title': 'Легендарный Снайпер AWP',
                        'tier': 'platinum',
                        'rarity': 'legendary',
                        'icon_emoji': '⚡',
                        'model_key': 'sword',
                        'condition_desc': 'Сыграть 100 часов в паре и выиграть матч Premier',
                        'required_value': 100,
                        'current_value': 84,
                        'lore': 'Клинок абсолютной меткости. Сияет золотыми искрами хедшотов.',
                        'is_unlocked': False
                    }
                ]
            },
            {
                'external_api_id': 'bg3',
                'title': 'Baldur\'s Gate 3',
                'media_type': 'games',
                'poster_url': 'https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/1086940/header.jpg',
                'rating': 9.8,
                'duration_minutes': 120,
                'genres': 'CRPG / Tactical / D&D 5e',
                'release_year': 2023,
                'max_lobby_players': 4,
                'requires_prime': False,
                'platforms': 'PC, PS5, Xbox Series',
                'description': 'Триумфальная ролевая сага Larian Studios. Кооператив на 4 игроков с полным погружением.',
                'trophies': [
                    {
                        'title': 'Узы Отряда Таверны',
                        'tier': 'gold',
                        'rarity': 'epic',
                        'icon_emoji': '🍺',
                        'model_key': 'grail',
                        'condition_desc': 'Собрать пати из 4 друзей и пройти Акт 1',
                        'required_value': 25,
                        'current_value': 25,
                        'lore': 'Чаша верности, испитая у ночного костра в Изумрудной Роще.',
                        'is_unlocked': True
                    },
                    {
                        'title': 'Корона Абсолют',
                        'tier': 'platinum',
                        'rarity': 'legendary',
                        'icon_emoji': '👑',
                        'model_key': 'crown',
                        'condition_desc': 'Пройти сюжетную кампанию на сложности «Доблесть» (Honor Mode)',
                        'required_value': 100,
                        'current_value': 100,
                        'lore': 'Венец абсолютной власти над Старшим Мозгом.',
                        'is_unlocked': True
                    }
                ]
            },
            {
                'external_api_id': 'dota2',
                'title': 'Dota 2',
                'media_type': 'games',
                'poster_url': 'https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/570/header.jpg',
                'rating': 9.1,
                'duration_minutes': 50,
                'genres': 'MOBA / Стратегия 5v5',
                'release_year': 2023,
                'max_lobby_players': 5,
                'requires_prime': False,
                'platforms': 'PC (Steam)',
                'description': 'Глубочайшая соревновательная MOBA в истории. Битвы 5 на 5 за контроль над Древним.',
                'trophies': [
                    {
                        'title': 'Хранитель Аегиса',
                        'tier': 'gold',
                        'rarity': 'epic',
                        'icon_emoji': '🛡️',
                        'model_key': 'shield',
                        'condition_desc': 'Сыграть 50 часов в паре на связке керри + саппорт',
                        'required_value': 50,
                        'current_value': 50,
                        'lore': 'Щит Аегис Чемпионов International.',
                        'is_unlocked': True
                    },
                    {
                        'title': 'Бессмертный Титан',
                        'tier': 'platinum',
                        'rarity': 'legendary',
                        'icon_emoji': '👑',
                        'model_key': 'crown',
                        'condition_desc': 'Сыграть 100 часов и разбить Трон соперников',
                        'required_value': 100,
                        'current_value': 62,
                        'lore': 'Венец верховного мага Бездны.',
                        'is_unlocked': False
                    }
                ]
            },
            {
                'external_api_id': 'eldenring',
                'title': 'Elden Ring: Shadow of the Erdtree',
                'media_type': 'games',
                'poster_url': 'https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/2778580/header.jpg',
                'rating': 9.7,
                'duration_minutes': 140,
                'genres': 'Souls-like / Dark Fantasy / Co-op',
                'release_year': 2024,
                'max_lobby_players': 3,
                'requires_prime': False,
                'platforms': 'PC, PS5, Xbox Series',
                'description': 'Шедевр FromSoftware. Земли Теней, сложнейшие боссы и бесшовный совместный забег.',
                'trophies': [
                    {
                        'title': 'Клинок Междуземья',
                        'tier': 'gold',
                        'rarity': 'legendary',
                        'icon_emoji': '🗡️',
                        'model_key': 'sword',
                        'condition_desc': 'Победить полубогов Мессмера и Радана',
                        'required_value': 40,
                        'current_value': 40,
                        'lore': 'Выкован из осколков Кольца Элден. Сияет чистым золотом благодати.',
                        'is_unlocked': True
                    },
                    {
                        'title': 'Владыка Древа Эрд',
                        'tier': 'platinum',
                        'rarity': 'legendary',
                        'icon_emoji': '🪐',
                        'model_key': 'ring',
                        'condition_desc': '100 часов в Землях Теней и открытие всех концовок',
                        'required_value': 100,
                        'current_value': 95,
                        'lore': 'Великая руна, объединяющая порядок вселенной.',
                        'is_unlocked': False
                    }
                ]
            },
            {
                'external_api_id': 'cyberpunk',
                'title': 'Cyberpunk 2077: Phantom Liberty',
                'media_type': 'games',
                'poster_url': 'https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/2138330/header.jpg',
                'rating': 9.4,
                'duration_minutes': 70,
                'genres': 'Киберпанк / Экшен-RPG',
                'release_year': 2023,
                'max_lobby_players': 2,
                'requires_prime': False,
                'platforms': 'PC, PS5, Xbox Series',
                'description': 'Шпионский триллер в Найт-Сити с Джонни Сильверхендом и Соломоном Ридом.',
                'trophies': [
                    {
                        'title': 'Кибер-сфера Реликт',
                        'tier': 'gold',
                        'rarity': 'legendary',
                        'icon_emoji': '🔮',
                        'model_key': 'orb',
                        'condition_desc': 'Завершить шпионскую ветку Догтауна',
                        'required_value': 35,
                        'current_value': 35,
                        'lore': 'Голографический биочип с квантовой душой рок-бунтаря.',
                        'is_unlocked': True
                    },
                    {
                        'title': 'Легенда Посмертия',
                        'tier': 'platinum',
                        'rarity': 'legendary',
                        'icon_emoji': '⚡',
                        'model_key': 'grail',
                        'condition_desc': 'Сыграть 100 часов в Найт-Сити и заказать коктейль имени себя',
                        'required_value': 100,
                        'current_value': 100,
                        'lore': 'Золотой бокал высшей славы среди наемников Найт-Сити.',
                        'is_unlocked': True
                    }
                ]
            },
            {
                'external_api_id': 'helldivers2',
                'title': 'Helldivers 2',
                'media_type': 'games',
                'poster_url': 'https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/553850/header.jpg',
                'rating': 9.3,
                'duration_minutes': 40,
                'genres': 'Ко-оп Шутер / Сатира',
                'release_year': 2024,
                'max_lobby_players': 4,
                'requires_prime': False,
                'platforms': 'PC, PS5 (Crossplay)',
                'description': 'Галактическая война за Управляемую Демократию против жуков и автоматонов. Ко-оп на 4 бойца.',
                'trophies': [
                    {
                        'title': 'Шлем Хеллдайвера',
                        'tier': 'silver',
                        'rarity': 'epic',
                        'icon_emoji': '🪖',
                        'model_key': 'helm',
                        'condition_desc': 'Эвакуироваться с 20 супер-образцами на сложности 8+',
                        'required_value': 20,
                        'current_value': 20,
                        'lore': 'Символ несокрушимой воли Супер-Земли.',
                        'is_unlocked': True
                    },
                    {
                        'title': 'Освободитель Малевелон-Крик',
                        'tier': 'gold',
                        'rarity': 'legendary',
                        'icon_emoji': '🔨',
                        'model_key': 'hammer',
                        'condition_desc': '100 часов боев против орд роботов без единого отступления',
                        'required_value': 100,
                        'current_value': 68,
                        'lore': 'Тяжелый молот возмездия демократии.',
                        'is_unlocked': False
                    }
                ]
            },
            {
                'external_api_id': 'arcane',
                'title': 'Аркейн (Arcane: League of Legends)',
                'media_type': 'series',
                'poster_url': 'https://static.tvmaze.com/uploads/images/original_untouched/536/1340287.jpg',
                'rating': 9.5,
                'duration_minutes': 360,
                'genres': 'Стимпанк / Драма / Анимация',
                'release_year': 2024,
                'max_lobby_players': 6,
                'requires_prime': False,
                'platforms': 'Netflix / Кинотеатр',
                'description': 'Шедевр мировой анимации от Riot Games и Fortiche о сестрах Джинкс и Вай.',
                'trophies': [
                    {
                        'title': 'Хекстек-Сфера Пилтовера',
                        'tier': 'gold',
                        'rarity': 'epic',
                        'icon_emoji': '⚡',
                        'model_key': 'crystal',
                        'condition_desc': 'Совместный просмотр всех эпизодов 1 сезона',
                        'required_value': 9,
                        'current_value': 9,
                        'lore': 'Магический кристалл, преобразивший Верхний Город.',
                        'is_unlocked': True
                    },
                    {
                        'title': 'Священный Грааль Зауна',
                        'tier': 'platinum',
                        'rarity': 'legendary',
                        'icon_emoji': '🧪',
                        'model_key': 'grail',
                        'condition_desc': 'Посмотреть оба сезона и пройти тест на знание лора',
                        'required_value': 18,
                        'current_value': 12,
                        'lore': 'Чаша алхимиков Зауна, пульсирующая мерцанием.',
                        'is_unlocked': False
                    }
                ]
            },
            {
                'external_api_id': 'dune2',
                'title': 'Дюна: Часть Вторая',
                'media_type': 'movies',
                'poster_url': 'https://upload.wikimedia.org/wikipedia/en/5/52/Dune_Part_Two_poster.jpeg',
                'rating': 9.2,
                'duration_minutes': 166,
                'genres': 'Фантастика / Эпос / IMAX',
                'release_year': 2024,
                'max_lobby_players': 4,
                'requires_prime': False,
                'platforms': 'Кинотеатр / Онлайн',
                'description': 'Грандиозный научно-фантастический шедевр Дени Вильнёва на песках Арракиса.',
                'trophies': [
                    {
                        'title': 'Песчаный Кристалл Спайса',
                        'tier': 'gold',
                        'rarity': 'epic',
                        'icon_emoji': '💎',
                        'model_key': 'crystal',
                        'condition_desc': 'Совместный просмотр фильма в Watch Party',
                        'required_value': 3,
                        'current_value': 3,
                        'lore': 'Чистейший кристалл пряности из логова песчаного червя Шаи-Хулуд.',
                        'is_unlocked': True
                    },
                    {
                        'title': 'Печать Муад\'Диба',
                        'tier': 'platinum',
                        'rarity': 'legendary',
                        'icon_emoji': '🪐',
                        'model_key': 'ring',
                        'condition_desc': 'Пройти викторину по языку фрименов и истории Атрейдесов',
                        'required_value': 10,
                        'current_value': 6,
                        'lore': 'Золотое кольцо герцогской династии Атрейдес.',
                        'is_unlocked': False
                    }
                ]
            },
            {
                'external_api_id': 'witcher3',
                'title': 'The Witcher 3: Wild Hunt (Next-Gen)',
                'media_type': 'games',
                'poster_url': 'https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/292030/header.jpg',
                'rating': 9.9,
                'duration_minutes': 180,
                'genres': 'RPG / Открытый мир / Фэнтези',
                'release_year': 2015,
                'max_lobby_players': 2,
                'requires_prime': False,
                'platforms': 'PC, PS5, Xbox Series, Switch',
                'description': 'Эпическая сага о ведьмаке Геральте из Ривии в поисках Цири и битве с Дикой Охотой.',
                'trophies': [
                    {
                        'title': 'Медальон Школы Волка',
                        'tier': 'gold',
                        'rarity': 'epic',
                        'icon_emoji': '🐺',
                        'model_key': 'shield',
                        'condition_desc': 'Завершить сюжетные дополнения Каменные Сердца и Кровь и Вино',
                        'required_value': 50,
                        'current_value': 50,
                        'lore': 'Дрожит при приближении магии и чудовищ.',
                        'is_unlocked': True
                    },
                    {
                        'title': 'Мастер Гвинта',
                        'tier': 'platinum',
                        'rarity': 'legendary',
                        'icon_emoji': '🃏',
                        'model_key': 'crown',
                        'condition_desc': 'Собрать полную колоду карт всех фракций Континента',
                        'required_value': 100,
                        'current_value': 90,
                        'lore': 'Золотая корона чемпиона турнира в Боклере.',
                        'is_unlocked': False
                    }
                ]
            },
            {
                'external_api_id': 'ittakestwo',
                'title': 'It Takes Two',
                'media_type': 'games',
                'poster_url': 'https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/1426210/header.jpg',
                'rating': 9.6,
                'duration_minutes': 90,
                'genres': 'Ко-оп Приключение / Платформер',
                'release_year': 2021,
                'max_lobby_players': 2,
                'requires_prime': False,
                'platforms': 'PC, PS5, Xbox, Switch (Friend Pass)',
                'description': 'Эталонное кооперативное приключение строго на двоих игроков с уникальными механиками каждого уровня.',
                'trophies': [
                    {
                        'title': 'Книга Любви Доктора Хакима',
                        'tier': 'gold',
                        'rarity': 'rare',
                        'icon_emoji': '📖',
                        'model_key': 'orb',
                        'condition_desc': 'Пройти все главы в режиме разделенного экрана или онлайн',
                        'required_value': 15,
                        'current_value': 15,
                        'lore': 'Волшебный артефакт взаимопонимания и командной работы.',
                        'is_unlocked': True
                    },
                    {
                        'title': 'Идеальный Дуэт',
                        'tier': 'platinum',
                        'rarity': 'legendary',
                        'icon_emoji': '🏆',
                        'model_key': 'grail',
                        'condition_desc': 'Найти все 25 мини-игр и победить напарника',
                        'required_value': 25,
                        'current_value': 25,
                        'lore': 'Кубок неразлучных напарников DuoQuest.',
                        'is_unlocked': True
                    }
                ]
            },
            {
                'external_api_id': 'valorant',
                'title': 'VALORANT',
                'media_type': 'games',
                'poster_url': 'https://media.valorant-api.com/maps/7eaecc1b-4337-bbf6-6ab9-04b8f06b3319/splash.png',
                'rating': 8.8,
                'duration_minutes': 40,
                'genres': 'Тактический Шутер / Геройский 5v5',
                'release_year': 2020,
                'max_lobby_players': 5,
                'requires_prime': True,
                'platforms': 'PC, PS5, Xbox Series',
                'description': 'Соревновательный тактический шутер 5 на 5 от Riot Games с уникальными способностями агентов.',
                'trophies': [
                    {
                        'title': 'Сфера Радианта',
                        'tier': 'gold',
                        'rarity': 'epic',
                        'icon_emoji': '💠',
                        'model_key': 'orb',
                        'condition_desc': 'Одержать 20 побед в рейтинговом стаке из 5 игроков',
                        'required_value': 20,
                        'current_value': 18,
                        'lore': 'Чистый концентрат энергии Раadianite.',
                        'is_unlocked': False
                    },
                    {
                        'title': 'Клинок Чемпионов VCT',
                        'tier': 'platinum',
                        'rarity': 'legendary',
                        'icon_emoji': '🗡️',
                        'model_key': 'sword',
                        'condition_desc': 'Достичь ранга Бессмертный или Радиант в дуо',
                        'required_value': 100,
                        'current_value': 45,
                        'lore': 'Сияющий керамбит чемпионов мирового тура.',
                        'is_unlocked': False
                    }
                ]
            },
            {
                'external_api_id': 'space_marine_2',
                'title': 'Warhammer 40,000: Space Marine 2',
                'media_type': 'games',
                'poster_url': 'https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/2183900/header.jpg',
                'rating': 9.1,
                'duration_minutes': 60,
                'genres': 'Экшен / Ко-оп Шутер / Sci-Fi',
                'release_year': 2024,
                'max_lobby_players': 3,
                'requires_prime': False,
                'platforms': 'PC, PS5, Xbox Series',
                'description': 'Беспощадная война Ультрамаринов против роя Тиранидов в кооперативном режиме Операций на 3 игроков.',
                'trophies': [
                    {
                        'title': 'Печать Чистоты Императора',
                        'tier': 'gold',
                        'rarity': 'epic',
                        'icon_emoji': '🦅',
                        'model_key': 'helm',
                        'condition_desc': 'Зачистить 6 кооперативных операций на беспощадной сложности',
                        'required_value': 6,
                        'current_value': 6,
                        'lore': 'Шлем лейтенанта Тита, закаленный в пламени битвы.',
                        'is_unlocked': True
                    },
                    {
                        'title': 'Громовой Молот Примарха',
                        'tier': 'platinum',
                        'rarity': 'legendary',
                        'icon_emoji': '🔨',
                        'model_key': 'hammer',
                        'condition_desc': 'Уничтожить 10 000 тиранидов в совместном отряде',
                        'required_value': 100,
                        'current_value': 72,
                        'lore': 'Оружие праведного гнева человечества.',
                        'is_unlocked': False
                    }
                ]
            },
            {
                'external_api_id': 'interstellar',
                'title': 'Интерстеллар (Interstellar)',
                'media_type': 'movies',
                'poster_url': 'https://upload.wikimedia.org/wikipedia/en/b/bc/Interstellar_film_poster.jpg',
                'rating': 9.7,
                'duration_minutes': 169,
                'genres': 'Научная Фантастика / Драма / Космос',
                'release_year': 2014,
                'max_lobby_players': 6,
                'requires_prime': False,
                'platforms': 'IMAX / Кинопоиск / Blu-Ray',
                'description': 'Фильм Кристофера Нолана о путешествии сквозь червоточину и горизонт событий черной дыры Гаргантюа.',
                'trophies': [
                    {
                        'title': 'Гравитационное Кольцо Гаргантюа',
                        'tier': 'gold',
                        'rarity': 'legendary',
                        'icon_emoji': '🪐',
                        'model_key': 'ring',
                        'condition_desc': 'Посмотреть фильм в ко-оп кинозале без единой паузы',
                        'required_value': 1,
                        'current_value': 1,
                        'lore': 'Искривляет пространство и время вокруг пьедестала.',
                        'is_unlocked': True
                    },
                    {
                        'title': 'Тессеракт Пятого Измерения',
                        'tier': 'platinum',
                        'rarity': 'legendary',
                        'icon_emoji': '💎',
                        'model_key': 'crystal',
                        'condition_desc': 'Расшифровать послание гравитационных часов Купера',
                        'required_value': 10,
                        'current_value': 10,
                        'lore': 'Кристалл квантовой сингулярности.',
                        'is_unlocked': True
                    }
                ]
            },
            {
                'external_api_id': 'oppenheimer',
                'title': 'Оппенгеймер (Oppenheimer)',
                'media_type': 'movies',
                'poster_url': 'https://upload.wikimedia.org/wikipedia/en/4/4a/Oppenheimer_%28film%29.jpg',
                'rating': 8.9,
                'duration_minutes': 180,
                'genres': 'Биография / История / Драма',
                'release_year': 2023,
                'max_lobby_players': 4,
                'requires_prime': False,
                'platforms': 'IMAX 70mm / Онлайн-кинотеатр',
                'description': 'Монументальная биографическая драма Кристофера Нолана о создателе атомного проекта «Манхэттен».',
                'trophies': [
                    {
                        'title': 'Сфера Тринити',
                        'tier': 'gold',
                        'rarity': 'epic',
                        'icon_emoji': '☢️',
                        'model_key': 'orb',
                        'condition_desc': 'Совместный просмотр и обсуждение фильма в лобби',
                        'required_value': 1,
                        'current_value': 1,
                        'lore': 'Цепная реакция мысли и истории.',
                        'is_unlocked': False
                    },
                    {
                        'title': 'Триумф Оскара',
                        'tier': 'platinum',
                        'rarity': 'legendary',
                        'icon_emoji': '👑',
                        'model_key': 'crown',
                        'condition_desc': 'Оценить все фильмы режиссера в каталоге',
                        'required_value': 5,
                        'current_value': 3,
                        'lore': 'Золотая награда киноакадемии.',
                        'is_unlocked': False
                    }
                ]
            },
            {
                'external_api_id': 'fallout_series',
                'title': 'Фоллаут (Fallout TV Series)',
                'media_type': 'series',
                'poster_url': 'https://static.tvmaze.com/uploads/images/original_untouched/599/1499142.jpg',
                'rating': 8.7,
                'duration_minutes': 480,
                'genres': 'Постапокалипсис / Фантастика / Вестерн',
                'release_year': 2024,
                'max_lobby_players': 5,
                'requires_prime': True,
                'platforms': 'Amazon Prime Video',
                'description': 'Экранизация легендарной игровой серии о жителях Убежища 33, Братстве Стали и радиоактивной Пустоши.',
                'trophies': [
                    {
                        'title': 'Шлем Силовой Брони T-60',
                        'tier': 'gold',
                        'rarity': 'epic',
                        'icon_emoji': '🪖',
                        'model_key': 'helm',
                        'condition_desc': 'Посмотреть все 8 серий первого сезона с друзьями',
                        'required_value': 8,
                        'current_value': 8,
                        'lore': 'Стальной реликвий Братства Стали.',
                        'is_unlocked': True
                    },
                    {
                        'title': 'Крышка Ядер-Колы Люкс',
                        'tier': 'platinum',
                        'rarity': 'legendary',
                        'icon_emoji': '🛡️',
                        'model_key': 'shield',
                        'condition_desc': 'Пройти марафон сериалов по видеоиграм',
                        'required_value': 20,
                        'current_value': 14,
                        'lore': 'Главная валюта радиоактивных пустошей.',
                        'is_unlocked': False
                    }
                ]
            },
            {
                'external_api_id': 'TheBoys',
                'title': 'Пацаны (The Boys)',
                'media_type': 'series',
                'poster_url': 'https://static.tvmaze.com/uploads/images/original_untouched/619/1547768.jpg',
                'rating': 8.6,
                'duration_minutes': 420,
                'genres': 'Сатира / Супергероика / Экшен',
                'release_year': 2019,
                'max_lobby_players': 6,
                'requires_prime': True,
                'platforms': 'Amazon Prime Video',
                'description': 'Дерзкий сериал о секретном отряде ЦРУ, противостоящем коррумпированным супергероям корпорации Vought.',
                'trophies': [
                    {
                        'title': 'Флакон Препарата V',
                        'tier': 'silver',
                        'rarity': 'rare',
                        'icon_emoji': '🧪',
                        'model_key': 'grail',
                        'condition_desc': 'Посмотреть сезон в компании друзей',
                        'required_value': 8,
                        'current_value': 8,
                        'lore': 'Синяя сыворотка сверхспособностей корпорации Vought.',
                        'is_unlocked': False
                    },
                    {
                        'title': 'Плащ Семёрки',
                        'tier': 'gold',
                        'rarity': 'epic',
                        'icon_emoji': '⚡',
                        'model_key': 'crown',
                        'condition_desc': 'Посмотреть все 4 сезона в Watch Party',
                        'required_value': 32,
                        'current_value': 24,
                        'lore': 'Вершина медийного рейтинга башни Vought.',
                        'is_unlocked': False
                    }
                ]
            }
        ]

        # Append 84 verified extra games, movies & series (total = 100 titles)
        trophy_models_games = ['sword', 'shield', 'hammer', 'helm', 'crown', 'grail', 'orb']
        trophy_models_cinema = ['crystal', 'ring', 'reel', 'tome', 'crown']
        for idx, extra in enumerate(EXTRA_MEDIA_ITEMS):
            item_copy = dict(extra)
            is_game = item_copy['media_type'] == 'games'
            m1 = trophy_models_games[idx % len(trophy_models_games)] if is_game else trophy_models_cinema[idx % len(trophy_models_cinema)]
            m2 = trophy_models_games[(idx + 2) % len(trophy_models_games)] if is_game else trophy_models_cinema[(idx + 1) % len(trophy_models_cinema)]
            title_short = item_copy['title'][:32]
            item_copy['trophies'] = [
                {
                    'title': f'Первопроходец: {title_short}',
                    'tier': 'gold',
                    'rarity': 'epic',
                    'icon_emoji': '🎮' if is_game else '🎬',
                    'model_key': m1,
                    'condition_desc': f'Сыграть или посмотреть «{item_copy["title"]}» вместе с друзьями',
                    'required_value': 10,
                    'current_value': 10 if idx % 3 == 0 else 4,
                    'lore': f'Памятная награда за совместное приключение в «{item_copy["title"]}».',
                    'is_unlocked': idx % 3 == 0,
                },
                {
                    'title': f'Легенда: {title_short}',
                    'tier': 'platinum',
                    'rarity': 'legendary',
                    'icon_emoji': '🏆',
                    'model_key': m2,
                    'condition_desc': f'Завершить все испытания и достижения в «{item_copy["title"]}»',
                    'required_value': 100,
                    'current_value': 65 if idx % 2 == 0 else 20,
                    'lore': f'Редкий платиновый артефакт истинного ценителя «{item_copy["title"]}».',
                    'is_unlocked': False,
                },
            ]
            media_list.append(item_copy)

        UserPedestal.objects.filter(user=main_user).delete()
        Trophy.objects.all().delete()

        # Remove any stale/duplicate legacy MediaItems without external_api_id or old Unsplash placeholders
        valid_ext_ids = {item['external_api_id'] for item in media_list}
        MediaItem.objects.exclude(external_api_id__in=valid_ext_ids).delete()

        created_items = {}
        all_trophies = []

        for item_data in media_list:
            t_list = item_data.pop('trophies')
            media, _ = MediaItem.objects.update_or_create(
                external_api_id=item_data['external_api_id'],
                defaults=item_data
            )
            created_items[item_data['external_api_id']] = media

            for t_data in t_list:
                unlocked_flag = t_data.pop('is_unlocked', False)
                trophy = Trophy.objects.create(media_item=media, **t_data)
                all_trophies.append((trophy, unlocked_flag))

        # 4. User Game Libraries (CHECKING REAL GAME OWNERSHIP)
        # LordCommander owns all games
        for ext_id, media in created_items.items():
            UserGameLibrary.objects.update_or_create(
                user=main_user,
                media_item=media,
                defaults={'is_owned': True, 'hours_played': 120, 'has_prime_license': True}
            )

        # CyberValkyrie owns Baldur's Gate 3, Cyberpunk, Arcane, BUT DOES NOT OWN CS2!
        for ext_id in ['bg3', 'cyberpunk', 'arcane', 'dune2']:
            if ext_id in created_items:
                UserGameLibrary.objects.update_or_create(
                    user=valk_user,
                    media_item=created_items[ext_id],
                    defaults={'is_owned': True, 'hours_played': 80, 'has_prime_license': True}
                )
        # Explicitly mark CS2 as NOT owned for CyberValkyrie
        if 'cs2' in created_items:
            UserGameLibrary.objects.update_or_create(
                user=valk_user,
                media_item=created_items['cs2'],
                defaults={'is_owned': False, 'hours_played': 0, 'has_prime_license': False}
            )

        # 5. Populate 12 Pedestals in the Hall for ALL users
        UserPedestal.objects.all().delete()
        for u in user_objs.values():
            for slot in range(1, 13):
                if slot <= len(all_trophies):
                    trophy, default_unlocked = all_trophies[slot - 1]
                    # Unlocked trophies for testing
                    is_unlocked = default_unlocked if u == main_user else (slot in [1, 2, 3, 5, 7, 9])
                    UserPedestal.objects.create(
                        user=u,
                        trophy=trophy,
                        slot_index=slot,
                        is_unlocked=is_unlocked,
                        completed_at=timezone.now() - timedelta(days=(13 - slot) * 2) if is_unlocked else None,
                        review=f"Трофей за {trophy.condition_desc}" if is_unlocked else ""
                    )

        # 6. Seed Shop Items (Hall Upgrades, Skins, Currency Packs)
        # Hall skins cost crystals (VIP currency), Pedestals and Particles cost coins!
        shop_catalog = [
            # Hall Skins (Priced in Crystals 💎 + free classic)
            {'item_key': 'hall_gothic', 'category': 'hall_skin', 'title': 'Тёмный Мрамор (Классика)', 'description': 'Базовый зал трофеев из тёмного мрамора с тёплым освещением', 'price_coins': 0, 'price_crystals': 0, 'icon_emoji': '🏛️', 'badge': 'База'},
            {'item_key': 'hall_celestial', 'category': 'hall_skin', 'title': 'Звёздный Зал', 'description': 'Космический зал с холодным лунным светом и сапфировыми лучами', 'price_coins': 0, 'price_crystals': 35, 'icon_emoji': '🌌', 'badge': 'VIP'},
            {'item_key': 'hall_cyberpunk', 'category': 'hall_skin', 'title': 'Кибер-Арена', 'description': 'Хромированный пол, неоновые линии и футуристичное освещение', 'price_coins': 0, 'price_crystals': 50, 'icon_emoji': '⚡', 'badge': 'Cyber'},
            {'item_key': 'hall_imperial', 'category': 'hall_skin', 'title': 'Императорский Дворец', 'description': 'Зал с золотыми акцентами, тёплым мрамором и солнечным сиянием', 'price_coins': 0, 'price_crystals': 75, 'icon_emoji': '👑', 'badge': 'Легенда'},
            # Pedestal Skins (Priced in DuoCoins 🪙 + free classic)
            {'item_key': 'ped_classic', 'category': 'pedestal_skin', 'title': 'Классический Мрамор', 'description': 'Стандартные восьмигранные постаменты из полированного камня', 'price_coins': 0, 'price_crystals': 0, 'icon_emoji': '🪨', 'badge': 'База'},
            {'item_key': 'ped_obsidian', 'category': 'pedestal_skin', 'title': 'Пьедестал Бездны', 'description': 'Тёмный обсидиан с рубиновыми руническими кольцами и шипами', 'price_coins': 450, 'price_crystals': 0, 'icon_emoji': '🔮', 'badge': 'New'},
            {'item_key': 'ped_neon', 'category': 'pedestal_skin', 'title': 'Голографический Неон', 'description': 'Парящая энергетическая платформа с парящими световыми кольцами', 'price_coins': 700, 'price_crystals': 0, 'icon_emoji': '💠', 'badge': 'Хит'},
            {'item_key': 'ped_dragon', 'category': 'pedestal_skin', 'title': 'Драконье Пламя', 'description': 'Кованая бронза с огненной чашей и руническим сиянием', 'price_coins': 950, 'price_crystals': 0, 'icon_emoji': '🐉', 'badge': 'Epic'},
            # Particles (Priced in DuoCoins 🪙 + free classic)
            {'item_key': 'part_gold', 'category': 'particles_skin', 'title': 'Золотые Искры', 'description': 'Тёплые парящие частицы золотистого света в воздухе зала', 'price_coins': 0, 'price_crystals': 0, 'icon_emoji': '✨', 'badge': 'База'},
            {'item_key': 'part_soul_flame', 'category': 'particles_skin', 'title': 'Пламя Синих Душ', 'description': 'Атмосферные ледяные светлячки, поднимающиеся от постаментов к сводам', 'price_coins': 350, 'price_crystals': 0, 'icon_emoji': '🔥', 'badge': ''},
            {'item_key': 'part_cyber_matrix', 'category': 'particles_skin', 'title': 'Изумрудные Глифы', 'description': 'Парящие в воздухе изумрудные частицы энергии', 'price_coins': 550, 'price_crystals': 0, 'icon_emoji': '💾', 'badge': ''},
            # Currency Packs (Donate)
            {'item_key': 'pack_starter', 'category': 'currency', 'title': 'Кошель Новобранца (+500 🪙)', 'description': '500 DuoCoins для первых улучшений зала трофеев', 'price_coins': 0, 'price_crystals': 0, 'icon_emoji': '💰', 'badge': '149 ₽'},
            {'item_key': 'pack_hero', 'category': 'currency', 'title': 'Сундук Героя (+2,500 🪙 + 50 💎)', 'description': '2,500 DuoCoins и 50 Кристаллов со скидкой 20%', 'price_coins': 0, 'price_crystals': 0, 'icon_emoji': '💎', 'badge': '599 ₽'},
            {'item_key': 'pack_emperor', 'category': 'currency', 'title': 'Казна Императора (+10,000 🪙 + 300 💎)', 'description': 'Максимальный запас валюты и открытие всех скинов зала', 'price_coins': 0, 'price_crystals': 0, 'icon_emoji': '👑', 'badge': '1,990 ₽'},
        ]

        for s_data in shop_catalog:
            ShopItem.objects.update_or_create(item_key=s_data['item_key'], defaults=s_data)

        # 7. Seed Rooms
        cs2_media = created_items.get('cs2')
        bg3_media = created_items.get('bg3')

        r1, _ = Room.objects.get_or_create(
            code='DQ-7701',
            defaults={
                'title': 'CS2: Full Stack Premier 15k+ ELO (Проверка Prime & Библиотеки)',
                'host': main_user,
                'game_item': cs2_media,
                'content_type': 'games',
                'max_players': 5,
                'privacy': 'public',
                'game_mode': 'Рейтинг Premier',
                'req_prime': True,
                'req_mic': True,
            }
        )
        RoomMember.objects.get_or_create(room=r1, user=main_user)
        RoomMember.objects.get_or_create(room=r1, user=valk_user) # Valkyrie DOES NOT OWN CS2 -> triggers missing game warning!

        self.stdout.write(self.style.SUCCESS(
            f"Successfully seeded DuoQuest v2.0: {len(created_items)} Titles, {len(all_trophies)} Trophies, {ShopItem.objects.count()} Shop Items, Libraries and Rooms."
        ))
