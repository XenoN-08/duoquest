import json
from django.test import TestCase, Client
from django.contrib.auth.models import User
from core.models import MediaItem, Room, RoomMember, Trophy, UserProfile, ShopItem
from core.forms import DuoQuestRegistrationForm
from core.views import filter_and_sort_media_queryset, serialize_user

class DjangoORMCRUDTests(TestCase):
    """
    Тестирование реализации CRUD (Create, Read, Update, Delete)
    через Django ORM и REST API.
    """

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='TestPlayer',
            email='test@duoquest.local',
            password='Password123!'
        )
        UserProfile.objects.create(user=self.user, tag_id='DQ-9999')
        # Simulate authenticated session
        self.client.force_login(self.user)
        session = self.client.session
        session['user_id'] = self.user.id
        session.save()

        # Seed initial item
        self.initial_item = MediaItem.objects.create(
            title='The Witcher 3: Wild Hunt',
            media_type='games',
            poster_url='https://images.unsplash.com/photo-1542751371-adc38448a05e',
            rating=9.8,
            duration_minutes=3000,
            description='Знаменитая ролевая игра о похождениях Геральта из Ривии.',
            genres='RPG / Open World',
            release_year=2015,
            max_lobby_players=1,
            requires_prime=False,
            platforms='PC, PS5, Xbox Series X, Switch'
        )

    # --------------------------------------------------------------------------
    # 1. ORM DIRECT CRUD TESTS (Прямое тестирование методов Django ORM)
    # --------------------------------------------------------------------------

    def test_orm_create(self):
        """[CREATE] Создание записи через MediaItem.objects.create(...)"""
        initial_count = MediaItem.objects.count()
        item = MediaItem.objects.create(
            title='Baldur Gate 3',
            media_type='games',
            poster_url='https://images.unsplash.com/photo-1542751371-adc38448a05e',
            rating=9.9,
            duration_minutes=6000,
            genres='CRPG / Co-Op',
            release_year=2023,
            max_lobby_players=4,
            requires_prime=False,
            platforms='PC, PS5, Xbox'
        )
        self.assertIsNotNone(item.id)
        self.assertEqual(MediaItem.objects.count(), initial_count + 1)
        self.assertEqual(item.title, 'Baldur Gate 3')

    def test_orm_read(self):
        """[READ] Выборка и фильтрация через MediaItem.objects.all(), .filter(), .get()"""
        # Все объекты
        all_items = MediaItem.objects.all()
        self.assertTrue(all_items.exists())

        # Фильтрация по категории
        games = MediaItem.objects.filter(media_type='games')
        self.assertIn(self.initial_item, games)

        # Выборка конкретного объекта по первичному ключу
        item = MediaItem.objects.get(id=self.initial_item.id)
        self.assertEqual(item.title, 'The Witcher 3: Wild Hunt')

    def test_orm_update(self):
        """[UPDATE] Обновление полей сущности через obj.save()"""
        item = MediaItem.objects.get(id=self.initial_item.id)
        item.title = 'The Witcher 3: Complete Edition'
        item.rating = 9.9
        item.save()

        # Проверка сохранения в базе данных
        item.refresh_from_db()
        self.assertEqual(item.title, 'The Witcher 3: Complete Edition')
        self.assertEqual(item.rating, 9.9)

    def test_orm_delete(self):
        """[DELETE] Удаление записи через obj.delete()"""
        item = MediaItem.objects.create(
            title='Временный Тайтл Для Удаления',
            media_type='movies',
            poster_url='https://images.unsplash.com/photo-1536440136628-849c177e76a1',
            rating=6.0
        )
        item_id = item.id
        self.assertTrue(MediaItem.objects.filter(id=item_id).exists())

        # Вызов метода удаления ORM
        item.delete()

        # Запись должна отсутствовать в БД
        self.assertFalse(MediaItem.objects.filter(id=item_id).exists())

    # --------------------------------------------------------------------------
    # 2. REST API CRUD TESTS (Тестирование контроллеров и HTTP API)
    # --------------------------------------------------------------------------

    def test_api_read_list(self):
        """GET /api/media/ - Получение списка сущностей"""
        response = self.client.get('/api/media/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'ok')
        self.assertGreaterEqual(data['count'], 1)

    def test_api_create(self):
        """POST /api/media/ - Создание сущности через API"""
        payload = {
            'title': 'Cyberpunk 2077: Phantom Liberty',
            'media_type': 'games',
            'rating': 9.4,
            'genres': 'Action / Sci-Fi RPG',
            'release_year': 2023,
            'duration_minutes': 35,
            'max_lobby_players': 1,
            'requires_prime': False,
            'platforms': 'PC, PS5, Xbox Series X',
            'poster_url': 'https://images.unsplash.com/photo-1542751371-adc38448a05e',
            'description': 'Шпионский триллер в Найт-Сити.',
            'auto_trophies': True
        }
        response = self.client.post(
            '/api/media/',
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data['status'], 'ok')
        self.assertEqual(data['item']['title'], 'Cyberpunk 2077: Phantom Liberty')
        
        # Проверяем, что в БД создались 2 трофея через ORM
        new_item = MediaItem.objects.get(id=data['item']['id'])
        self.assertEqual(new_item.trophies.count(), 2)

    def test_api_read_detail(self):
        """GET /api/media/<id>/ - Получение детальной информации"""
        response = self.client.get(f'/api/media/{self.initial_item.id}/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'ok')
        self.assertEqual(data['item']['id'], self.initial_item.id)

    def test_api_update(self):
        """PUT /api/media/<id>/ - Обновление сущности через API"""
        update_data = {
            'title': 'The Witcher 3: Next-Gen Ray Tracing',
            'rating': 10.0,
            'description': 'Обновленная версия игры с поддержкой трассировки лучей.'
        }
        response = self.client.put(
            f'/api/media/{self.initial_item.id}/',
            data=json.dumps(update_data),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'ok')
        self.assertEqual(data['item']['title'], 'The Witcher 3: Next-Gen Ray Tracing')

        # Проверка в базе данных
        self.initial_item.refresh_from_db()
        self.assertEqual(self.initial_item.title, 'The Witcher 3: Next-Gen Ray Tracing')

    def test_api_delete(self):
        """DELETE /api/media/<id>/ - Удаление сущности через API"""
        item_to_delete = MediaItem.objects.create(
            title='Удаляемый фильм',
            media_type='movies',
            rating=7.0
        )
        delete_id = item_to_delete.id

        response = self.client.delete(f'/api/media/{delete_id}/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'ok')

        # Проверка отсутствия в базе
        self.assertFalse(MediaItem.objects.filter(id=delete_id).exists())

    # --------------------------------------------------------------------------
    # 3. ROOM (LOBBY) CRUD TESTS
    # --------------------------------------------------------------------------

    def test_room_crud(self):
        """Полный цикл CRUD для лобби (Room) через ORM"""
        # [C] Create
        room = Room.objects.create(
            code='DQ-TEST',
            title='Тестовое Лобби',
            host=self.user,
            game_item=self.initial_item,
            content_type='games',
            max_players=4,
            game_mode='Co-op Campaign'
        )
        RoomMember.objects.create(room=room, user=self.user)
        self.assertTrue(Room.objects.filter(code='DQ-TEST').exists())

        # [R] Read
        room_from_db = Room.objects.get(code='DQ-TEST')
        self.assertEqual(room_from_db.title, 'Тестовое Лобби')

        # [U] Update via API
        update_payload = {
            'title': 'Обновленное Ко-оп Лобби (Premier)',
            'max_players': 5,
            'game_mode': 'Ranked Match'
        }
        res_update = self.client.post(
            f'/api/rooms/{room.code}/update/',
            data=json.dumps(update_payload),
            content_type='application/json'
        )
        self.assertEqual(res_update.status_code, 200)
        room.refresh_from_db()
        self.assertEqual(room.title, 'Обновленное Ко-оп Лобби (Premier)')
        self.assertEqual(room.max_players, 5)

        # [D] Delete via API
        res_delete = self.client.post(f'/api/rooms/{room.code}/delete/')
        self.assertEqual(res_delete.status_code, 200)
        self.assertFalse(Room.objects.filter(code='DQ-TEST').exists())

    # --------------------------------------------------------------------------
    # 4. CRUD DEDICATED PAGE TEST
    # --------------------------------------------------------------------------

    def test_crud_page_view(self):
        """GET /crud/ - Проверка рендеринга страницы отчета CRUD"""
        response = self.client.get('/crud/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Реализация CRUD через ORM')
        self.assertContains(response, 'MediaItem.objects.create')


# ==============================================================================
# 5. SESSIONS & COOKIES UNIT TESTS (Лабораторная работа: Sessions & Cookies)
# ==============================================================================

class DjangoSessionAndCookieTests(TestCase):
    """
    Автоматические тесты для проверки работы Session и Cookies:
    - Конфигурация параметров безопасности cookies
    - Установка и удаление cookies через response
    - Запись и чтение сессионных данных
    - Изменение сложных структур с флагом modified = True
    - Управление временем жизни (set_expiry) и полный сброс (flush)
    - Декодирование данных сессии из таблицы django_session
    """

    def setUp(self):
        self.client = Client()

    def test_session_cookies_dashboard_view(self):
        """Проверка загрузки дашборда и инкремента счётчика визитов в сессии"""
        # Первый визит
        res1 = self.client.get('/sessions-cookies/')
        self.assertEqual(res1.status_code, 200)
        self.assertEqual(self.client.session.get('visit_count'), 1)
        self.assertIn('first_visit', self.client.session)
        self.assertIn('recently_viewed_games', self.client.session)

        # Второй визит
        res2 = self.client.get('/sessions-cookies/')
        self.assertEqual(res2.status_code, 200)
        self.assertEqual(self.client.session.get('visit_count'), 2)

    def test_cookie_set_via_api(self):
        """Установка cookie через response.set_cookie с флагами безопасности"""
        payload = {
            'key': 'test_player_theme',
            'value': 'synthwave_neon',
            'max_age': 86400 * 7,
            'httponly': True,
            'samesite': 'Lax'
        }
        res = self.client.post(
            '/api/cookies/set/',
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn('test_player_theme', res.cookies)
        cookie = res.cookies['test_player_theme']
        self.assertEqual(cookie.value, 'synthwave_neon')
        self.assertTrue(cookie['httponly'])
        self.assertEqual(cookie['samesite'], 'Lax')
        self.assertEqual(cookie['max-age'], 86400 * 7)

    def test_cookie_delete_via_api(self):
        """Удаление cookie через response.delete_cookie"""
        # Сначала устанавливаем
        self.client.cookies['temp_cookie'] = 'to_be_deleted'
        
        payload = {'key': 'temp_cookie'}
        res = self.client.post(
            '/api/cookies/delete/',
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn('temp_cookie', res.cookies)
        # При удалении куки max-age устанавливается в 0
        self.assertEqual(res.cookies['temp_cookie']['max-age'], 0)

    def test_session_mutable_data_and_modified_flag(self):
        """Проверка сохранения изменяемых структур (списков) с флагом modified=True"""
        payload = {
            'action': 'add_recent_game',
            'title': 'DuoQuest Arena 3D',
            'genre': 'Tactical Co-op'
        }
        res = self.client.post(
            '/api/sessions/action/',
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(res.status_code, 200)
        recent_games = self.client.session.get('recently_viewed_games', [])
        self.assertTrue(any(g['title'] == 'DuoQuest Arena 3D' for g in recent_games))

    def test_session_expiry_and_flush(self):
        """Проверка управления временем жизни (set_expiry) и полного сброса (flush)"""
        # Инициализируем данные в сессии
        session = self.client.session
        session['user_status'] = 'VIP_Gamer'
        session['cart_count'] = 3
        session.save()

        # Установка времени жизни до закрытия браузера
        res_exp = self.client.post(
            '/api/sessions/action/',
            data=json.dumps({'action': 'set_expiry', 'mode': 'browser_close'}),
            content_type='application/json'
        )
        self.assertEqual(res_exp.status_code, 200)

        # Полный сброс сессии через flush
        res_flush = self.client.post(
            '/api/sessions/action/',
            data=json.dumps({'action': 'flush_session'}),
            content_type='application/json'
        )
        self.assertEqual(res_flush.status_code, 200)
        # После flush сессия очищена
        self.assertEqual(len(self.client.session.keys()), 0)


# ==============================================================================
# 6. DATA DISPLAY, SEARCH, FILTERING, SORTING & PAGINATION TESTS (Лекция 10)
# ==============================================================================

class CatalogSearchFilterSortPaginationTests(TestCase):
    """
    Автоматизированные тесты для лабораторной работы по Лекции 10:
    «Реализация отображения, поиска, фильтрации, сортировки и пагинации данных».
    """

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='catalog_tester', password='password123')
        self.client.force_login(self.user)
        items_data = [
            {
                'title': 'Counter-Strike 2',
                'media_type': 'games',
                'poster_url': 'https://images.unsplash.com/photo-1542751371-adc38448a05e',
                'rating': 9.2,
                'duration_minutes': 45,
                'genres': 'Tactical FPS / Shooter',
                'release_year': 2023,
                'max_lobby_players': 5,
                'requires_prime': True,
                'platforms': 'PC (Steam)',
                'description': 'Командный соревновательный шутер 5 на 5.'
            },
            {
                'title': 'Baldur Gate 3',
                'media_type': 'games',
                'poster_url': 'https://images.unsplash.com/photo-1578632767115-351597cf2477',
                'rating': 9.8,
                'duration_minutes': 120,
                'genres': 'CRPG / Fantasy',
                'release_year': 2023,
                'max_lobby_players': 4,
                'requires_prime': False,
                'platforms': 'PC, PS5, Xbox',
                'description': 'Эпическая ролевая игра по правилам D&D.'
            },
            {
                'title': 'The Witcher 3: Wild Hunt',
                'media_type': 'games',
                'poster_url': 'https://images.unsplash.com/photo-1538481199705-c710c4e965fc',
                'rating': 9.9,
                'duration_minutes': 180,
                'genres': 'RPG / Open World',
                'release_year': 2015,
                'max_lobby_players': 2,
                'requires_prime': False,
                'platforms': 'PC, PS5, Switch',
                'description': 'Приключения ведьмака Геральта из Ривии.'
            },
            {
                'title': 'Дюна: Часть Вторая',
                'media_type': 'movies',
                'poster_url': 'https://images.unsplash.com/photo-1550745165-9bc0b252726f',
                'rating': 9.4,
                'duration_minutes': 166,
                'genres': 'Sci-Fi / IMAX',
                'release_year': 2024,
                'max_lobby_players': 4,
                'requires_prime': False,
                'platforms': 'IMAX / Кинопоиск',
                'description': 'Научно-фантастический эпос на Арракисе.'
            },
            {
                'title': 'Интерстеллар',
                'media_type': 'movies',
                'poster_url': 'https://images.unsplash.com/photo-1446776811953-b23d57bd21aa',
                'rating': 9.7,
                'duration_minutes': 169,
                'genres': 'Sci-Fi / Космос',
                'release_year': 2014,
                'max_lobby_players': 6,
                'requires_prime': False,
                'platforms': 'IMAX / Blu-Ray',
                'description': 'Путешествие через червоточину.'
            },
            {
                'title': 'Фоллаут (Fallout)',
                'media_type': 'series',
                'poster_url': 'https://images.unsplash.com/photo-1509198397868-475647b2a1e5',
                'rating': 8.7,
                'duration_minutes': 480,
                'genres': 'Постапокалипсис / Sci-Fi',
                'release_year': 2024,
                'max_lobby_players': 5,
                'requires_prime': True,
                'platforms': 'Amazon Prime Video',
                'description': 'История жителей Убежища 33.'
            },
            {
                'title': 'Аркейн (Arcane)',
                'media_type': 'series',
                'poster_url': 'https://images.unsplash.com/photo-1451187580459-43490279c0fa',
                'rating': 9.5,
                'duration_minutes': 360,
                'genres': 'Стимпанк / Анимация',
                'release_year': 2021,
                'max_lobby_players': 6,
                'requires_prime': False,
                'platforms': 'Netflix',
                'description': 'Противостояние Пилтовера и Зауна.'
            },
        ]
        for data in items_data:
            MediaItem.objects.create(**data)

    def test_catalog_html_table_and_empty_state(self):
        """1. Проверка вывода HTML-таблицы и блока {% empty %} при отсутствии совпадений"""
        res = self.client.get('/catalog/')
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, '<table')
        self.assertContains(res, 'Counter-Strike 2')

        # Запрос, который ничего не найдет -> должен сработать {% empty %}
        res_empty = self.client.get('/catalog/?q=НесуществующийТайтл99999')
        self.assertEqual(res_empty.status_code, 200)
        self.assertContains(res_empty, 'Ничего не найдено')

    def test_catalog_text_search_multi_field(self):
        """2. Поиск по тексту через Q и icontains по названию, жанрам, описанию и платформам"""
        # Поиск по описанию ("Геральта")
        res_desc = self.client.get('/catalog/?q=Геральта')
        self.assertEqual(res_desc.status_code, 200)
        self.assertEqual(res_desc.context['total_filtered'], 1)
        self.assertEqual(res_desc.context['page_obj'][0].title, 'The Witcher 3: Wild Hunt')

        # Поиск по жанру ("Sci-Fi")
        res_genre = self.client.get('/catalog/?q=Sci-Fi')
        self.assertEqual(res_genre.status_code, 200)
        self.assertEqual(res_genre.context['total_filtered'], 3)

    def test_catalog_category_and_range_filters(self):
        """3. Фильтрация по категории (type, prime) и диапазону (min_rating, max_rating, min_year, max_year)"""
        # Только игры с рейтингом >= 9.8
        res = self.client.get('/catalog/?type=games&min_rating=9.8')
        self.assertEqual(res.status_code, 200)
        titles = [item.title for item in res.context['page_obj']]
        self.assertEqual(len(titles), 2)
        self.assertIn('Baldur Gate 3', titles)
        self.assertIn('The Witcher 3: Wild Hunt', titles)

        # Диапазон годов 2023..2024 и статус Prime = yes
        res_prime = self.client.get('/catalog/?min_year=2023&max_year=2024&prime=yes')
        self.assertEqual(res_prime.status_code, 200)
        prime_titles = [item.title for item in res_prime.context['page_obj']]
        self.assertEqual(len(prime_titles), 2)
        self.assertIn('Counter-Strike 2', prime_titles)
        self.assertIn('Фоллаут (Fallout)', prime_titles)

    def test_catalog_safe_sorting(self):
        """4. Безопасная сортировка по разрешенным полям и защита от произвольных строк в sort"""
        # Сортировка по убыванию рейтинга (-rating)
        res_desc = self.client.get('/catalog/?sort=-rating&size=10')
        items_desc = list(res_desc.context['page_obj'])
        self.assertEqual(items_desc[0].title, 'The Witcher 3: Wild Hunt')
        self.assertEqual(items_desc[-1].title, 'Фоллаут (Fallout)')

        # Сортировка по возрастанию года (release_year)
        res_year = self.client.get('/catalog/?sort=release_year&size=10')
        items_year = list(res_year.context['page_obj'])
        self.assertEqual(items_year[0].release_year, 2014)

        # Попытка передать невалидное поле сортировки — не должно вызывать ошибку, срабатывает fallback 'title'
        res_invalid = self.client.get('/catalog/?sort=sql_injection_field;DROP_TABLE')
        self.assertEqual(res_invalid.status_code, 200)
        self.assertEqual(res_invalid.context['sort'], 'title')

    def test_catalog_pagination_and_query_preservation(self):
        """5. Пагинация (Paginator), проверка границ номера страницы и сохранение параметров в ссылках"""
        # 7 записей, размер страницы 3 -> должно быть 3 страницы (3 + 3 + 1)
        res_p1 = self.client.get('/catalog/?size=3&sort=title&type=games')
        self.assertEqual(res_p1.status_code, 200)
        # Игр всего 3, проверим на всех 7 записях без фильтра type
        res_all_p1 = self.client.get('/catalog/?size=3&sort=rating&q=a')
        paginator = res_all_p1.context['paginator']
        page_obj = res_all_p1.context['page_obj']
        self.assertEqual(page_obj.number, 1)
        self.assertTrue(page_obj.has_next())
        # Проверка сохранения параметров q, sort, size в строке base_query_string
        base_qs = res_all_p1.context['base_query_string']
        self.assertIn('q=a', base_qs)
        self.assertIn('sort=rating', base_qs)
        self.assertIn('size=3', base_qs)

        # Проверка некорректных номеров страниц (page=-10 и page=999)
        res_neg = self.client.get('/catalog/?size=3&page=-10')
        self.assertEqual(res_neg.context['page_obj'].number, 1)

        res_huge = self.client.get('/catalog/?size=3&page=999')
        self.assertEqual(res_huge.context['page_obj'].number, res_huge.context['paginator'].num_pages)

    def test_api_media_filter_sort_and_pagination(self):
        """6. Проверка REST API /api/media/ с фильтрацией по диапазону, сортировкой и пагинацией"""
        res = self.client.get('/api/media/?min_rating=9.4&sort=-rating&page=1&size=2')
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data['status'], 'ok')
        self.assertEqual(data['count'], 2)
        self.assertEqual(data['total_filtered'], 5)
        self.assertIsNotNone(data['pagination'])
        self.assertEqual(data['pagination']['total_pages'], 3)
        self.assertTrue(data['pagination']['has_next'])
        self.assertEqual(data['items'][0]['title'], 'The Witcher 3: Wild Hunt')

    def test_catalog_ajax_dynamic_response(self):
        """7. Проверка динамической подгрузки каталога без перезагрузки страницы (AJAX / Fetch)"""
        res = self.client.get(
            '/catalog/?type=games&sort=-rating&size=2&page=1',
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data['status'], 'ok')
        self.assertEqual(data['total_filtered'], 3)
        self.assertEqual(len(data['items']), 2)
        self.assertEqual(data['items'][0]['title'], 'The Witcher 3: Wild Hunt')
        self.assertTrue(data['has_next'])
        self.assertEqual(data['next_page_number'], 2)

    def test_security_csrf_and_xss_protection(self):
        """8. Проверка защиты (Лекция 12): CSRF-токен в X-CSRFToken и автоэкранирование XSS"""
        # 1) Проверка экранирования XSS в шаблоне при передаче вредоносной строки в поиск
        xss_payload = '<script>alert("XSS")</script>'
        res_xss = self.client.get('/catalog/', {'q': xss_payload})
        self.assertEqual(res_xss.status_code, 200)
        html = res_xss.content.decode('utf-8')
        self.assertNotIn('<script>alert("XSS")</script>', html)
        self.assertIn('&lt;script&gt;', html)

        # 2) Проверка обязательности заголовка X-CSRFToken для POST-запроса (без @csrf_exempt)
        sec_user = User.objects.create_user(username='sec_user', password='password123')
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(sec_user)
        page_res = csrf_client.get('/catalog/')
        csrf_token = page_res.cookies['csrftoken'].value
        media_id = MediaItem.objects.first().id

        # Без CSRF-токена сервер обязан отклонить POST с кодом 403 Forbidden
        res_no_csrf = csrf_client.post(f'/api/settings/library/{media_id}/toggle/')
        self.assertEqual(res_no_csrf.status_code, 403)

        # С заголовком X-CSRFToken запрос проходит успешно (200 OK)
        res_with_csrf = csrf_client.post(
            f'/api/settings/library/{media_id}/toggle/',
            HTTP_X_CSRFTOKEN=csrf_token
        )
        self.assertEqual(res_with_csrf.status_code, 200)
        self.assertEqual(res_with_csrf.json()['status'], 'ok')

    def test_login_required_and_logout(self):
        """9. Проверка @login_required и выхода из аккаунта (/logout/)"""
        anon_client = Client()
        for url in ('/', '/catalog/', '/profile/', '/crud/'):
            res = anon_client.get(url)
            self.assertEqual(res.status_code, 302)
            self.assertTrue(res['Location'].startswith('/login/'))

        # После выхода (/logout/) повторный переход на защищённую страницу перенаправляет на /login/
        res_logout = self.client.get('/logout/')
        self.assertEqual(res_logout.status_code, 302)
        self.assertEqual(res_logout['Location'], '/login/')

        res_after = self.client.get('/catalog/')
        self.assertEqual(res_after.status_code, 302)
        self.assertTrue(res_after['Location'].startswith('/login/'))


# ==============================================================================
# 7. UNIT TESTS & NEGATIVE SCENARIOS (ЛЗ 13: Arrange-Act-Assert)
# ==============================================================================

class UnitLogicTests(TestCase):
    """
    Модульные тесты (Unit Tests): проверяют отдельные функции, модели и формы
    без запуска HTTP-стека по схеме Arrange-Act-Assert.
    """

    def test_user_profile_generates_unique_tag_id(self):
        """[UNIT] Автоматическая генерация уникального тега DQ-XXXX при сохранении профиля"""
        # Arrange
        u1 = User.objects.create_user(username='unit_u1', password='Password123')
        u2 = User.objects.create_user(username='unit_u2', password='Password123')

        # Act
        p1 = UserProfile.objects.create(user=u1)
        p2 = UserProfile.objects.create(user=u2)

        # Assert
        self.assertTrue(p1.tag_id.startswith('DQ-'))
        self.assertTrue(p2.tag_id.startswith('DQ-'))
        self.assertNotEqual(p1.tag_id, p2.tag_id)

    def test_serialize_user_hides_private_email_and_status_for_other_viewers(self):
        """[UNIT] Сериализатор скрывает email и игровой статус от посторонних пользователей"""
        # Arrange
        owner = User.objects.create_user(username='owner_u', email='secret@example.com', password='Password123')
        other = User.objects.create_user(username='other_u', email='other@example.com', password='Password123')
        UserProfile.objects.create(user=owner, privacy_status='hidden', game_status='Секретный рейд')

        # Act
        data_for_self = serialize_user(owner, viewer=owner)
        data_for_other = serialize_user(owner, viewer=other)

        # Assert
        self.assertEqual(data_for_self['email'], 'secret@example.com')
        self.assertEqual(data_for_self['game_status'], 'Секретный рейд')
        self.assertEqual(data_for_other['email'], '')
        self.assertEqual(data_for_other['game_status'], 'В сети')

    def test_filter_and_sort_queryset_fallback_on_invalid_params(self):
        """[UNIT] Функция фильтрации корректно обрабатывает мусорные числа и невалидную сортировку"""
        # Arrange
        MediaItem.objects.create(
            title='Alpha Game',
            media_type='games',
            poster_url='https://example.com/a.jpg',
            rating=8.5,
            release_year=2022,
            max_lobby_players=4,
        )

        # Act
        qs, cleaned, _ = filter_and_sort_media_queryset({
            'min_rating': 'not_a_number',
            'min_year': 'abc',
            'sort': 'unknown_column; DROP TABLE core_mediaitem;',
        })

        # Assert
        self.assertEqual(qs.count(), 1)
        self.assertEqual(cleaned['min_rating'], '')
        self.assertEqual(cleaned['min_year'], '')
        self.assertEqual(cleaned['sort'], 'title')

    def test_registration_form_rejects_duplicate_email(self):
        """[UNIT] Форма регистрации отклоняет уже зарегистрированный email"""
        # Arrange
        User.objects.create_user(username='existing_gamer', email='dup@duoquest.io', password='Password123!')

        # Act
        form = DuoQuestRegistrationForm(data={
            'username': 'new_gamer',
            'email': 'DUP@duoquest.io',
            'platform': 'PC',
            'discord_tag': 'New#0001',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })

        # Assert
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)


class NegativeAndAccessControlTests(TestCase):
    """
    Негативные интеграционные сценарии (ЛЗ 13):
    - невалидные данные (пустое название, отрицательный рейтинг/длительность)
    - анонимный доступ к защищённым маршрутам и API
    - попытка удалить или изменить чужой объект (чужое лобби -> 403 Forbidden)
    - обращение к несуществующей записи (-> 404 Not Found)
    - успешный вход через форму /login/ и доступ к /profile/
    """

    def setUp(self):
        self.owner = User.objects.create_user(username='host_alice', email='alice@test.io', password='Password123!')
        self.intruder = User.objects.create_user(username='guest_bob', email='bob@test.io', password='Password123!')
        UserProfile.objects.create(user=self.owner)
        UserProfile.objects.create(user=self.intruder)

        self.room = Room.objects.create(
            code='DQ-5501',
            title='Приватное лобби Алисы',
            host=self.owner,
            content_type='games',
            max_players=4,
        )

    def test_create_media_empty_title_returns_400_and_not_saved(self):
        """[NEGATIVE] Пустое название при создании тайтла -> 400, запись в БД не создаётся"""
        # Arrange
        self.client.force_login(self.owner)
        before_count = MediaItem.objects.count()

        # Act
        res = self.client.post(
            '/api/media/',
            data=json.dumps({'title': '   ', 'media_type': 'games', 'rating': 8.0}),
            content_type='application/json'
        )

        # Assert
        self.assertEqual(res.status_code, 400)
        self.assertEqual(MediaItem.objects.count(), before_count)

    def test_create_media_negative_rating_or_duration_returns_400(self):
        """[NEGATIVE] Отрицательный рейтинг или длительность <= 0 -> 400, запись не создана"""
        # Arrange
        self.client.force_login(self.owner)
        before_count = MediaItem.objects.count()

        # Act
        res_bad_rating = self.client.post(
            '/api/media/',
            data=json.dumps({'title': 'Bad Rating Game', 'rating': -5}),
            content_type='application/json'
        )
        res_bad_duration = self.client.post(
            '/api/media/',
            data=json.dumps({'title': 'Bad Duration Game', 'rating': 8.0, 'duration_minutes': 0}),
            content_type='application/json'
        )

        # Assert
        self.assertEqual(res_bad_rating.status_code, 400)
        self.assertEqual(res_bad_duration.status_code, 400)
        self.assertEqual(MediaItem.objects.count(), before_count)

    def test_anonymous_cannot_create_or_delete_media_via_api(self):
        """[NEGATIVE] Анонимный пользователь получает 401 при попытке создать или удалить запись"""
        # Arrange
        item = MediaItem.objects.create(
            title='Protected Item',
            media_type='games',
            poster_url='https://example.com/p.jpg',
            rating=9.0
        )

        # Act
        res_create = self.client.post(
            '/api/media/',
            data=json.dumps({'title': 'Anon Hack'}),
            content_type='application/json'
        )
        res_delete = self.client.delete(f'/api/media/{item.id}/')

        # Assert
        self.assertEqual(res_create.status_code, 401)
        self.assertEqual(res_delete.status_code, 401)
        self.assertTrue(MediaItem.objects.filter(id=item.id).exists())

    def test_nonexistent_media_returns_404(self):
        """[NEGATIVE] Запрос несуществующего тайтла возвращает 404 Not Found"""
        # Act
        res = self.client.get('/api/media/999999/')

        # Assert
        self.assertEqual(res.status_code, 404)

    def test_foreign_room_delete_and_update_returns_403(self):
        """[NEGATIVE] Чужой пользователь не может удалить или изменить лобби другого хоста (403)"""
        # Arrange
        self.client.force_login(self.intruder)

        # Act
        res_protected_delete = self.client.get(f'/rooms/{self.room.code}/protected-delete/')
        res_api_delete = self.client.post(f'/api/rooms/{self.room.code}/delete/')
        res_api_update = self.client.post(
            f'/api/rooms/{self.room.code}/update/',
            data=json.dumps({'title': 'Взломанное лобби'}),
            content_type='application/json'
        )

        # Assert
        self.assertEqual(res_protected_delete.status_code, 403)
        self.assertEqual(res_api_delete.status_code, 403)
        self.assertEqual(res_api_update.status_code, 403)
        self.room.refresh_from_db()
        self.assertEqual(self.room.title, 'Приватное лобби Алисы')

    def test_login_form_flow_and_profile_access(self):
        """[INTEGRATION] Полный сценарий: форма входа /login/ -> редирект -> /profile/ -> /logout/"""
        # Act 1: вход с неверным паролем оставляет на странице входа (200)
        res_bad = self.client.post('/login/', {'username': 'host_alice', 'password': 'WrongPassword'})
        self.assertEqual(res_bad.status_code, 200)

        # Act 2: вход с верным паролем перенаправляет на /profile/
        res_ok = self.client.post('/login/', {'username': 'host_alice', 'password': 'Password123!', 'next': '/profile/'})
        self.assertRedirects(res_ok, '/profile/')

        # Act 3: профиль открывается для вошедшего пользователя
        res_profile = self.client.get('/profile/')
        self.assertEqual(res_profile.status_code, 200)
        self.assertContains(res_profile, 'host_alice')

    def test_register_profile_activation_and_email_login(self):
        """[INTEGRATION] Полный цикл: регистрация -> профиль сохранён -> активация -> вход по email"""
        # Act 1: регистрация нового игрока через /register/
        res_reg = self.client.post('/register/', {
            'username': 'NewHero99',
            'email': 'newhero@duoquest.io',
            'platform': 'PS5',
            'discord_tag': 'NewHero#9999',
            'password1': 'HeroPass2026!',
            'password2': 'HeroPass2026!',
        })
        self.assertEqual(res_reg.status_code, 200)
        new_user = User.objects.get(username='NewHero99')
        self.assertFalse(new_user.is_active)

        # Проверяем, что UserProfile был создан с выбранной платформой и Discord-тегом
        profile = UserProfile.objects.get(user=new_user)
        self.assertEqual(profile.platform, 'PS5')
        self.assertEqual(profile.discord_tag, 'NewHero#9999')
        self.assertEqual(profile.coins, 1500)

        # Act 2: активация по ссылке из контекста
        activation_url = res_reg.context['activation_url']
        res_act = self.client.get(activation_url)
        self.assertEqual(res_act.status_code, 200)
        new_user.refresh_from_db()
        self.assertTrue(new_user.is_active)

        # Act 3: выход и повторный вход по EMAIL (без учёта регистра)
        self.client.get('/logout/')
        res_email_login = self.client.post('/login/', {
            'username': 'NEWHERO@duoquest.io',
            'password': 'HeroPass2026!',
            'next': '/catalog/',
        })
        self.assertRedirects(res_email_login, '/catalog/')

    def test_shop_buy_deducts_currency_and_re_equip_is_free(self):
        """[INTEGRATION] Магазин: покупка списывает монеты/кристаллы, повторное надевание бесплатно"""
        # Arrange
        self.client.force_login(self.owner)
        profile = UserProfile.objects.get(user=self.owner)
        profile.coins = 1000
        profile.crystals = 60
        profile.save()

        ShopItem.objects.create(
            item_key='ped_obsidian',
            category='pedestal_skin',
            title='Пьедестал Бездны',
            price_coins=450,
            price_crystals=0,
        )
        ShopItem.objects.create(
            item_key='hall_celestial',
            category='hall_skin',
            title='Звёздный Зал',
            price_coins=0,
            price_crystals=35,
        )

        # Act 1: покупка постамента за 450 монет
        res_buy_ped = self.client.post(
            '/api/shop/buy/',
            data=json.dumps({'item_key': 'ped_obsidian'}),
            content_type='application/json'
        )
        self.assertEqual(res_buy_ped.status_code, 200)
        data1 = res_buy_ped.json()
        self.assertEqual(data1['action'], 'purchased')
        self.assertEqual(data1['coins'], 550)
        self.assertEqual(data1['pedestal_skin'], 'obsidian')
        self.assertIn('ped_obsidian', data1['owned_shop_items'])

        # Act 2: повторное надевание уже купленного постамента НЕ должно списывать монеты
        res_equip_ped = self.client.post(
            '/api/shop/buy/',
            data=json.dumps({'item_key': 'ped_obsidian'}),
            content_type='application/json'
        )
        self.assertEqual(res_equip_ped.status_code, 200)
        data2 = res_equip_ped.json()
        self.assertEqual(data2['action'], 'equipped')
        self.assertEqual(data2['coins'], 550)

        # Act 3: покупка темы зала за 35 кристаллов
        res_buy_hall = self.client.post(
            '/api/shop/buy/',
            data=json.dumps({'item_key': 'hall_celestial'}),
            content_type='application/json'
        )
        self.assertEqual(res_buy_hall.status_code, 200)
        data3 = res_buy_hall.json()
        self.assertEqual(data3['crystals'], 25)
        self.assertEqual(data3['hall_skin'], 'celestial')






