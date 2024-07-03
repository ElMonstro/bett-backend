from pathlib import Path

import environ

from .application import *  # noqa: F403

# PATHS
# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent
APPS_DIR = BASE_DIR / "app"
INTERFACES_DIR = APPS_DIR / "interfaces"
ASSETS_DIR = INTERFACES_DIR / "assets"

# DJANGO ENVIRON
env = environ.Env(DJANGO_DEBUG=(bool, False))

# DEBUG
DEBUG = env.bool("DJANGO_DEBUG")

# AWS SSM PARAMETERS
LOAD_CLOUD_SECRETS = env.bool("LOAD_CLOUD_SECRETS", default=False)

if LOAD_CLOUD_SECRETS is True:
    from config.settings.utils.aws_ssm_parameters import ParameterStore

    AWS_SSM_PARAMETER_PATH = env("AWS_SSM_PARAMETER_PATH")
    store = ParameterStore(
        aws_access_key_id=env("AWS_ACCESS_KEY"),
        aws_secret_access_key=env("AWS_SECRET_KEY"),
        region_name=env("AWS_REGION"),
    )
    parameters = store.get_parameters_by_path(path=AWS_SSM_PARAMETER_PATH)
    ParameterStore.update_environment_variables(parameters)

# APPLICATIONS
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "health_check",
    "health_check.db",
    "rest_framework",
    "rest_framework_simplejwt",
    "phonenumber_field",
    "drf_spectacular",
    "drf_spectacular_sidecar",
    "corsheaders",
    "jazzmin",
]

LOCAL_APPS = [
    "app.data.apps.DataConfig",
    "app.interfaces.api.apps.ApiConfig",
    "app.interfaces.cli.apps.CliConfig",
    "app.interfaces.web.apps.WebConfig",
]

INSTALLED_APPS = THIRD_PARTY_APPS + LOCAL_APPS + DJANGO_APPS

ROOT_URLCONF = "config.urls"

WSGI_APPLICATION = "config.wsgi.application"

# TEMPLATES
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [str(INTERFACES_DIR / "templates")],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.template.context_processors.i18n",
                "django.template.context_processors.media",
                "django.template.context_processors.static",
                "django.template.context_processors.tz",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# DATABASE
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env.str("POSTGRES_DB"),
        "USER": env.str("POSTGRES_USER"),
        "PASSWORD": env.str("POSTGRES_PASSWORD"),
        "HOST": env.str("POSTGRES_HOST"),
        "PORT": env.str("POSTGRES_PORT", None),
        "ATOMIC_REQUESTS": True,
    },
}

# MIDDLEWARE
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# PASSWORD VALIDATORS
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

# PASSWORD HASHERS
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
    "django.contrib.auth.hashers.BCryptSHA256PasswordHasher",
    "django.contrib.auth.hashers.ScryptPasswordHasher",
]

# SECURITY
SESSION_COOKIE_HTTPONLY = True

CSRF_COOKIE_HTTPONLY = True

X_FRAME_OPTIONS = "DENY"

# CACHES
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": env("REDIS_URL"),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "IGNORE_EXCEPTIONS": False,
        },
        "KEY_PREFIX": env.str("PROJECT_ENVIRONMENT", default="dev"),
    },
}

# GENERAL
LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True

# DEFAULT PRIMARY KEY FIELD
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# STATIC
STATIC_URL = "static/"

STATIC_ROOT = str(INTERFACES_DIR / "staticfiles")

STATICFILES_DIRS = [str(ASSETS_DIR / "static")]

STATICFILES_FINDERS = [
    "django.contrib.staticfiles.finders.FileSystemFinder",
    "django.contrib.staticfiles.finders.AppDirectoriesFinder",
]

# MEDIA
MEDIA_URL = "/media/"

MEDIA_ROOT = str(ASSETS_DIR / "media")

# DJANGO ADMIN
ADMIN_URL = env.str("DJANGO_ADMIN_URL", default="kunguni/")

# ENVIRONMENT
PROJECT_ENVIRONMENT = env.str("PROJECT_ENVIRONMENT", default="Dev")

# LOGGING
LOGGING = {
    "version": 1,
    "disable_existing_loggers": True,
    "formatters": {
        "verbose": {
            "format": "%(levelname)s %(asctime)s %(module)s %(process)d %(thread)d %(message)s",
        },
    },
    "handlers": {
        "console": {
            "level": "DEBUG" if DEBUG else "INFO",
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {"level": "DEBUG" if DEBUG else "INFO", "handlers": ["console"]},
    "loggers": {
        "django": {
            "level": "DEBUG" if DEBUG else "INFO",
            "handlers": ["console"],
            "propagate": False,
        },
        "django.db.backends": {
            "level": "DEBUG" if DEBUG else "INFO",
            "handlers": ["console"],
            "propagate": False,
        },
        # Errors logged by the SDK itself
        "sentry_sdk": {
            "level": "DEBUG" if DEBUG else "INFO",
            "handlers": ["console"],
            "propagate": False,
        },
        "django.security.DisallowedHost": {
            "level": "DEBUG" if DEBUG else "INFO",
            "handlers": ["console"],
            "propagate": False,
        },
    },
}

# CELERY
# https://docs.celeryq.dev/en/stable/userguide/configuration.html
if USE_TZ:
    CELERY_TIMEZONE = TIME_ZONE

CELERY_BROKER_URL = env(
    "CELERY_BROKER_URL",
    default="amqp://guest:guest@localhost:5672/%2F",
)

CELERY_RESULT_BACKEND = "db+postgresql://{user}:{password}@{host}/{db}".format(
    user=env.str("POSTGRES_USER"),
    password=env.str("POSTGRES_PASSWORD"),
    host=env.str("POSTGRES_HOST"),
    db=env.str("POSTGRES_DB"),
)

CELERY_RESULT_EXTENDED = True

CELERY_RESULT_BACKEND_ALWAYS_RETRY = True

CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True

CELERY_RESULT_BACKEND_MAX_RETRIES = 10

CELERY_ACCEPT_CONTENT = ["json"]

CELERY_TASK_SERIALIZER = "json"

CELERY_RESULT_SERIALIZER = "json"

CELERY_TASK_TIME_LIMIT = 5 * 60

CELERY_TASK_SOFT_TIME_LIMIT = 60

CELERY_BEAT_SCHEDULER = "django_celery_beat.schedulers:DatabaseScheduler"

CELERY_WORKER_SEND_TASK_EVENTS = True

CELERY_TASK_SEND_SENT_EVENT = True

CELERY_APP_NAME = f"{PROJECT_ENVIRONMENT} App"


# OTP
OTP_EXPIRE_TIME = env.int("OTP_EXPIRE_TIME", default=10)

# REQUESTS
REQUESTS_CONNECT_TIMEOUT = env.int("REQUESTS_CONNECT_TIMEOUT", default=15)

REQUESTS_READ_TIMEOUT = env.int("REQUESTS_READ_TIMEOUT", default=30)

POSTING_RULES: dict[str, set[str]] = {
    "unknown": {"app.application.posting_rules.base.UnknownEventPostingRule"},
    "transfer": {"app.application.posting_rules.transfer.TransferPostingRule"},
}
STP_WHITELIST_IPS = env("STP_WHITELIST_IPS")


JAZZMIN_SETTINGS = {
    "site_title": "Ninibet Admin",
    "site_header": "Ninibet Admin",
    "site_brand": "Ninibet",
}

TOKEN_SECRET_KEY = env("TOKEN_SECRET_KEY")
GALAXSYS_SECRET_KEY = env("GALAXSYS_SECRET_KEY")
GALAXSYS_OPERATOR_ID = env("GALAXSYS_OPERATOR_ID", default="H6654D11")

MPESA_BASE_URL = env("MPESA_BASE_URL")
BULKSMS_API_KEY = env("BULKSMS_API_KEY")
BULKSMS_SENDER_NAME = env("BULKSMS_SENDER_NAME")
BULKSMS_SENDER_NAME = env("BULKSMS_SENDER_NAME")
BULKSMS_URL = env.str("BULKSMS_URL")
BULKSMS_SENDER_PROMOTIONAL = env("BULKSMS_SENDER_PROMOTIONAL")
