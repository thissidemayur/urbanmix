"""
Django settings for the Urban Mixed-Use Building Portal (urbanmix project).

Configuration is read from environment variables, optionally loaded from a local
``.env`` file (copy ``.env.example`` to ``.env``). No third-party package is needed.
"""
import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


# --------------------------------------------------------------------------
# Environment handling
# --------------------------------------------------------------------------
def _read_env_file(path):
    """Read simple KEY=VALUE lines from a .env file into a dict."""
    values = {}
    if not path.is_file():
        return values
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, _, value = line.partition('=')
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
            value = value[1:-1]          # allow KEY="value with spaces"
        values[key.strip()] = value
    return values


for _key, _value in _read_env_file(BASE_DIR / '.env').items():
    os.environ.setdefault(_key, _value)    # real environment variables win


def env_bool(name, default=False):
    """True for 1/true/yes/on (any case). Previously only the literal '1' worked."""
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in ('1', 'true', 'yes', 'on')


def env_list(name, default=''):
    return [item.strip() for item in os.environ.get(name, default).split(',') if item.strip()]


# --------------------------------------------------------------------------
# Core
# --------------------------------------------------------------------------
DEBUG = env_bool('DJANGO_DEBUG', True)

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', '')
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = 'django-insecure-dev-key-change-in-production'
    else:
        raise ImproperlyConfigured('DJANGO_SECRET_KEY must be set when DJANGO_DEBUG is off.')

ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS', '127.0.0.1,localhost')
CSRF_TRUSTED_ORIGINS = env_list('DJANGO_CSRF_TRUSTED_ORIGINS')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'building',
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

ROOT_URLCONF = 'urbanmix.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],                      # all templates live inside the building app
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'building.context_processors.project_meta',
            ],
        },
    },
]

WSGI_APPLICATION = 'urbanmix.wsgi.application'
ASGI_APPLICATION = 'urbanmix.asgi.application'


# --------------------------------------------------------------------------
# Database (SQLite, see report Chapter 7)
# --------------------------------------------------------------------------
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# --------------------------------------------------------------------------
# Authentication
# --------------------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard'
LOGOUT_REDIRECT_URL = 'login'


# --------------------------------------------------------------------------
# Internationalisation
# --------------------------------------------------------------------------
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True


# --------------------------------------------------------------------------
# Static files
# --------------------------------------------------------------------------
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'   # target of `python manage.py collectstatic`


# --------------------------------------------------------------------------
# Project information shown in the portal (edit here or use environment variables)
# --------------------------------------------------------------------------
PROJECT_META = {
    'title': 'Urban Mixed-Use Design Challenge',
    'subtitle': 'B+G+9 Mixed-Use Building Information Portal',
    'team': ['Hunny Mehra', 'Mayur Pal'],
    'programme': 'B.Tech CSE',
    'supervisor': os.environ.get('PORTAL_SUPERVISOR', ''),      # empty = hidden
    'university': os.environ.get('PORTAL_UNIVERSITY', 'Lovely Professional University'),
    'year': '2026',
}

# Self-registration creates read-only "viewer" accounts. Set to 0 to disable it.
PORTAL_ALLOW_SIGNUP = env_bool('PORTAL_ALLOW_SIGNUP', True)


# --------------------------------------------------------------------------
# Production hardening (only active when DJANGO_DEBUG is off)
# --------------------------------------------------------------------------
if not DEBUG:
    # Secure cookies need HTTPS. Set DJANGO_SECURE_COOKIES=0 to test DEBUG=0 on plain
    # http://127.0.0.1 - otherwise the browser would silently drop the session cookie.
    _secure = env_bool('DJANGO_SECURE_COOKIES', True)
    SESSION_COOKIE_SECURE = _secure
    CSRF_COOKIE_SECURE = _secure
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = 'same-origin'
