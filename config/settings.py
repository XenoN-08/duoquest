import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'django-insecure-local-dev-only-change-in-prod')
DEBUG = os.environ.get('DJANGO_DEBUG', 'True').lower() in ('true', '1', 'yes')
ALLOWED_HOSTS = [
    h.strip() for h in os.environ.get('DJANGO_ALLOWED_HOSTS', '127.0.0.1,localhost').split(',') if h.strip()
]

LOGIN_URL = '/login/'
LOGIN_REDIRECT_URL = '/catalog/'
LOGOUT_REDIRECT_URL = '/login/'

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'core',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]
WSGI_APPLICATION = 'config.wsgi.application'
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}
LANGUAGE_CODE = 'ru-ru'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ==============================================================================
# SESSIONS & COOKIES CONFIGURATION (Лабораторная работа: Sessions & Cookies)
# ==============================================================================
# Движок хранения сессий: сохранение в реляционной базе данных (таблица django_session)
SESSION_ENGINE = 'django.contrib.sessions.backends.db'

# Имя cookie для идентификатора сессии
SESSION_COOKIE_NAME = 'duoquest_sessionid'

# Срок жизни cookie сессии (1209600 секунд = 14 дней)
SESSION_COOKIE_AGE = 1209600

# Защита cookie: флаг HttpOnly запрещает чтение сессионной куки через клиентский JavaScript (защита от XSS)
SESSION_COOKIE_HTTPONLY = True

# Передача cookie только по HTTPS (для локальной разработки по HTTP установлено в False)
SESSION_COOKIE_SECURE = False

# Политика SameSite для защиты от CSRF-атак ('Lax' или 'Strict')
SESSION_COOKIE_SAMESITE = 'Lax'

# Автоматическое сохранение сессии и обновление срока её действия при каждом запросе
SESSION_SAVE_EVERY_REQUEST = True

# Завершение сессии при закрытии окна браузера (False — персистентная сессия)
SESSION_EXPIRE_AT_BROWSER_CLOSE = False

