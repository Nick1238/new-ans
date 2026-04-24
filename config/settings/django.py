import os
from pathlib import Path

import environ


env = environ.Env()

BASE_DIR = Path(__file__).resolve().parent.parent.parent
env.read_env(os.path.join(BASE_DIR, ".env"), overwrite=True)


def env_list(value):
    return [item.strip() for item in value.split(",") if item.strip()]


SECRET_KEY = env("SECRET_KEY", cast=str)
DEBUG = env("DEBUG", cast=bool, default=False)

if DEBUG:
    ALLOWED_HOSTS = ["*"]
else:
    ALLOWED_HOSTS = env(
        "ALLOWED_HOSTS",
        cast=env_list,
        default="localhost,127.0.0.1,0.0.0.0",
    )

BASE_DOMAIN = (
    f"{env('SCHEMA', cast=str, default='http')}://"
    f"{env('DOMAIN', cast=str, default='localhost:8000')}"
)

CSRF_TRUSTED_ORIGINS = env(
    "CSRF_TRUSTED_ORIGINS",
    cast=env_list,
    default="",
)


INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django.middleware.locale.LocaleMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


LANGUAGE_CODE = env("LANGUAGE_CODE", cast=str, default="en-us")
TIME_ZONE = env("TIME_ZONE", cast=str, default="UTC")

USE_I18N = True
USE_TZ = True


STATIC_URL = env("STATIC_URL", cast=str, default="/static/")
STATIC_ROOT = os.path.join(BASE_DIR, env("STATIC_ROOT", cast=str, default="static"))

MEDIA_URL = env("MEDIA_URL", cast=str, default="/uploads/")
MEDIA_ROOT = os.path.join(BASE_DIR, env("MEDIA_ROOT", cast=str, default="uploads"))


DEFAULT_AUTO_FIELD = env(
    "DEFAULT_AUTO_FIELD",
    cast=str,
    default="django.db.models.BigAutoField",
)
APPEND_SLASH = env("APPEND_SLASH", cast=bool, default=False)
ADMIN_ENABLED = env("ADMIN_ENABLED", cast=bool, default=True)
