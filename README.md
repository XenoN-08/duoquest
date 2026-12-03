# DuoQuest — Платформа совместного подбора игр, фильмов и сериалов

Веб-приложение на **Django 6** для подбора кооперативных игр, фильмов и сериалов, управления лобби, библиотекой тайтлов и 3D-залом трофеев (**Three.js**).

---

## Основные возможности

- **Каталог медиа (`/catalog/`)**:
  - Поиск по названию, описанию, жанрам и платформам (`Q` + `icontains`).
  - Фильтрация по категории (`games`, `movies`, `series`), наличию Prime, диапазонам рейтинга, года выпуска и числу игроков (`__gte`, `__lte`).
  - Безопасная сортировка по белому списку полей (`ALLOWED_MEDIA_SORTS`) со стабильным вторичным ключом `id`.
  - Пагинация (`Paginator`) с сохранением параметров фильтрации и переключением вида (таблица / карточки).
- **Динамический интерфейс без перезагрузки страницы (Fetch / AJAX)**:
  - Живой поиск с задержкой `debounce` (300 мс), динамическая фильтрация, сортировка и пагинация с синхронизацией URL (`history.pushState`).
  - Мгновенное добавление/удаление игр из личной библиотеки (`POST /api/settings/library/<id>/toggle/`) и просмотр деталей в модальном окне.
- **Аутентификация, сессии и безопасность**:
  - Регистрация с проверкой уникальности email, активация по токену, вход (`LoginView`), выход (`/logout/`) и защита страниц декоратором `@login_required`.
  - Проверка прав владельца (`room.host == request.user`) при изменении и удалении лобби (`403 Forbidden`).
  - Защита от **CSRF** (передача заголовка `X-CSRFToken` в `fetch`), **XSS** (автоэкранирование шаблонов + `escapeHtml` в JS + `SESSION_COOKIE_HTTPONLY = True`), **SQL-инъекций** (параметризованный Django ORM + белый список сортировок) и серверная валидация входных данных.
- **3D-зал трофеев и ко-оп лобби (`/`)**:
  - Интерактивный 3D-зал на **Three.js**, система свайпов и совпадений (Match), магазин и профиль игрока (`/profile/`).
- **Панель CRUD через Django ORM (`/crud/`)** и **демо Sessions & Cookies (`/sessions-cookies/`)**.

---

## Быстрый запуск локально

```bash
# 1. Клонировать репозиторий
git clone https://github.com/XenoN-08/duoquest.git
cd duoquest

# 2. Создать и активировать виртуальное окружение
python -m venv venv
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# Linux / macOS:
# source venv/bin/activate

# 3. Установить зависимости
pip install -r requirements.txt

# 4. (Опционально) скопировать .env.example в .env и задать свои переменные окружения

# 5. Применить миграции и заполнить базу (100 игр, фильмов и сериалов + 200 трофеев)
python manage.py migrate
python manage.py seed_data

# 6. Запустить сервер разработки
python manage.py runserver
```

После запуска откройте в браузере: `http://127.0.0.1:8000/login/`

### Тестовые аккаунты (после `seed_data`)

| Логин | Пароль | Описание |
| --- | --- | --- |
| `LordCommander` | `duoquest123` | Основной тестовый игрок (PRO, Prime, 2400 монет) |
| `CyberValkyrie` | `duoquest123` | Второй игрок (для проверки чужих лобби и свайпов) |
| `PixelKnight` | `duoquest123` | Игрок с Prime |
| `CinemaGeek` | `duoquest123` | Любитель кино и сериалов |

---

## Тестирование и покрытие кода

Все тесты независимы, используют отдельную тестовую базу данных и написаны по схеме **Arrange–Act–Assert**.

### Запуск всех тестов одной командой

```bash
python manage.py test core
```

### Запуск с отчётом о покрытии (`coverage`)

```bash
coverage run --source=core,config --omit="*/migrations/*" manage.py test core
coverage report -m
```

### Что покрыто тестами (37 тестов)

- **Модульные тесты (`UnitLogicTests`)**: генерация уникального `tag_id`, скрытие приватных полей в сериализаторе, обработка некорректных параметров фильтрации/сортировки, валидация дубликата email в форме регистрации.
- **Интеграционные тесты каталога (`CatalogSearchFilterSortPaginationTests`)**: отображение списка, поиск, фильтрация по категориям и диапазонам, безопасная сортировка, пагинация, AJAX-ответы, защита CSRF/XSS, `@login_required` и `/logout/`.
- **Тесты CRUD и ORM (`DjangoORMCRUDTests`)**: `CREATE`, `READ`, `UPDATE`, `DELETE` через Django ORM и REST API для медиа-тайтлов и лобби.
- **Тесты сессий и cookies (`DjangoSessionAndCookieTests`)**: счётчик визитов, `set_cookie` с флагами `HttpOnly`/`SameSite`, `delete_cookie`, `request.session.modified = True`, `set_expiry`, `flush`.
- **Негативные сценарии, авторизация и магазин (`NegativeAndAccessControlTests`)**: пустое название (`400`), отрицательный рейтинг и нулевая длительность (`400`), запрет анонимного создания/удаления (`401`), несуществующая запись (`404`), попытка удалить или изменить чужое лобби (`403`), полный цикл регистрации, сохранения профиля, активации, входа по логину или email, а также покупка и бесплатное переключение скинов в магазине.

### Пример отчёта о покрытии

```text
Ran 37 tests in 11.511s — OK

Name                   Stmts   Miss  Cover
------------------------------------------
config/settings.py        30      0   100%
config/urls.py             8      1    88%
core/admin.py             53      0   100%
core/forms.py             44      9    80%
core/models.py           172     16    91%
core/tests.py            383      0   100%
core/views.py           1247    690    45%
------------------------------------------
TOTAL                   2026    802    60%
```

---

## Структура проекта

```text
duoquest_project/
├── config/                 # Настройки Django, маршруты (urls.py), WSGI/ASGI
├── core/
│   ├── management/commands/seed_data.py  # Наполнение БД тестовыми данными
│   ├── migrations/         # Миграции базы данных
│   ├── templates/core/     # HTML-шаблоны (index, catalog, login, register, profile, crud)
│   ├── forms.py            # Формы регистрации и входа
│   ├── models.py           # Модели БД (MediaItem, Room, Trophy, UserProfile и др.)
│   ├── tests.py            # Модульные, интеграционные и негативные тесты (35 шт.)
│   └── views.py            # Контроллеры страниц и REST API
├── static/                 # Стили (styles.css), скрипты (app.js, theme-config.js, three-scene.js)
├── .env.example            # Шаблон переменных окружения
├── .gitignore              # Исключения для Git (venv, db.sqlite3, .env, .coverage)
├── manage.py
├── README.md
└── requirements.txt
```

