"""
Django settings for JobVista project.
"""

from pathlib import Path
import os
import dj_database_url


BASE_DIR = Path(__file__).resolve().parent.parent


# --------------------------------------------------
# ENVIRONMENT CONFIGURATION
# --------------------------------------------------

def env_bool(name, default=False):
    return os.environ.get(
        name, str(default)
    ).lower() in ("true", "1", "yes", "on")


def env_list(name, default=""):
    return [
        value.strip()
        for value in os.environ.get(name, default).split(",")
        if value.strip()
    ]


# --------------------------------------------------
# SECURITY
# --------------------------------------------------

DEBUG = env_bool("JOBVISTA_DEBUG", True)

SECRET_KEY = os.environ.get(
    "JOBVISTA_SECRET_KEY",
    "django-insecure-local-development-key-change-before-deployment"
)

if not DEBUG:
    if SECRET_KEY.startswith("django-insecure-"):
        raise ValueError(
            "Set a secure JOBVISTA_SECRET_KEY for production."
        )

ALLOWED_HOSTS = env_list(
    "JOBVISTA_ALLOWED_HOSTS",
    "127.0.0.1,localhost"
)

CSRF_TRUSTED_ORIGINS = env_list(
    "JOBVISTA_CSRF_TRUSTED_ORIGINS"
)

if not DEBUG and not ALLOWED_HOSTS:
    raise ValueError(
        "Set JOBVISTA_ALLOWED_HOSTS for production."
    )


# --------------------------------------------------
# APPLICATIONS
# --------------------------------------------------

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'accounts',
    'companies',
    'jobs',
    'dashboard',
    'cloudinary_storage',
]


# --------------------------------------------------
# MIDDLEWARE
# --------------------------------------------------

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',

    # Static file serving in production
    'whitenoise.middleware.WhiteNoiseMiddleware',

    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


# --------------------------------------------------
# URL CONFIGURATION
# --------------------------------------------------

ROOT_URLCONF = 'config.urls'


# --------------------------------------------------
# TEMPLATES
# --------------------------------------------------

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]


WSGI_APPLICATION = 'config.wsgi.application'


# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

DATABASE_URL = os.environ.get('DATABASE_URL')

if DATABASE_URL:

    # Render / Neon PostgreSQL
    DATABASES = {
        'default': dj_database_url.config(
            default=DATABASE_URL,
            conn_max_age=600,
            conn_health_checks=True,
            ssl_require=not DEBUG,
        )
    }

elif not DEBUG:

    raise ValueError(
        "DATABASE_URL must be configured for production PostgreSQL."
    )

else:

    # Local Development - MySQL
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.mysql',
            'NAME': os.environ.get(
                'JOBVISTA_DB_NAME', 'jobvista_db'
            ),
            'USER': os.environ.get(
                'JOBVISTA_DB_USER', 'root'
            ),
            'PASSWORD': os.environ.get(
                'JOBVISTA_DB_PASSWORD', ''
            ),
            'HOST': os.environ.get(
                'JOBVISTA_DB_HOST', 'localhost'
            ),
            'PORT': os.environ.get(
                'JOBVISTA_DB_PORT', '3306'
            ),
            'OPTIONS': {
                'charset': 'utf8mb4',
            },
            'CONN_MAX_AGE': 60,
        }
    }


# --------------------------------------------------
# PASSWORD VALIDATION
# --------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# --------------------------------------------------
# LANGUAGE AND TIME
# --------------------------------------------------

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Asia/Kolkata'

USE_I18N = True

USE_TZ = True


# --------------------------------------------------
# STATIC FILES
# --------------------------------------------------

STATIC_URL = '/static/'

STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

STATIC_ROOT = BASE_DIR / 'staticfiles'

STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage',
    },
}


# --------------------------------------------------
# EMAIL CONFIGURATION
# --------------------------------------------------

EMAIL_USE_CONSOLE = env_bool(
    "JOBVISTA_EMAIL_USE_CONSOLE", DEBUG
)

if EMAIL_USE_CONSOLE:

    EMAIL_BACKEND = (
        'django.core.mail.backends.console.EmailBackend'
    )

else:

    EMAIL_BACKEND = (
        'django.core.mail.backends.smtp.EmailBackend'
    )

    EMAIL_HOST = os.environ.get(
        'JOBVISTA_EMAIL_HOST', 'smtp.gmail.com'
    )

    EMAIL_PORT = int(
        os.environ.get('JOBVISTA_EMAIL_PORT', '587')
    )

    EMAIL_USE_TLS = True

    EMAIL_HOST_USER = os.environ.get(
        'JOBVISTA_EMAIL', ''
    )

    EMAIL_HOST_PASSWORD = os.environ.get(
        'JOBVISTA_EMAIL_PASSWORD', ''
    )

    DEFAULT_FROM_EMAIL = os.environ.get(
        'JOBVISTA_DEFAULT_FROM_EMAIL',
        EMAIL_HOST_USER
    )


# --------------------------------------------------
# DEFAULT PRIMARY KEY
# --------------------------------------------------

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# --------------------------------------------------
# MEDIA FILES
# --------------------------------------------------

MEDIA_URL = '/media/'

MEDIA_ROOT = BASE_DIR / 'media'


# --------------------------------------------------
# AUTHENTICATION
# --------------------------------------------------

LOGIN_URL = 'login'

LOGIN_REDIRECT_URL = 'role_redirect'

LOGOUT_REDIRECT_URL = 'home'


# --------------------------------------------------
# PRODUCTION SECURITY
# --------------------------------------------------

if not DEBUG:

    # Render HTTPS proxy
    SECURE_PROXY_SSL_HEADER = (
        'HTTP_X_FORWARDED_PROTO',
        'https'
    )

    SECURE_SSL_REDIRECT = True

    # Secure Cookies
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

    # Browser Security
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'
    SECURE_REFERRER_POLICY = 'same-origin'

    # HSTS
    SECURE_HSTS_SECONDS = int(
        os.environ.get(
            'JOBVISTA_HSTS_SECONDS', '31536000'
        )
    )

    SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool(
        'JOBVISTA_HSTS_INCLUDE_SUBDOMAINS', False
    )

    SECURE_HSTS_PRELOAD = env_bool(
        'JOBVISTA_HSTS_PRELOAD', False
    )

else:

    # Local Development
    SECURE_SSL_REDIRECT = False
    SESSION_COOKIE_SECURE = False
    CSRF_COOKIE_SECURE = False
