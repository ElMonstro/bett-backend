# ruff: noqa: F405

from socket import gethostbyname_ex
from socket import gethostname

from .base import *  # noqa: F403

# GENERAL
SECRET_KEY = env("DJANGO_SECRET_KEY")

# ALLOWED HOSTS
INTERNAL_HOST = [gethostname(), *list(set(gethostbyname_ex(gethostname())[2]))]
ALLOWED_HOSTS = INTERNAL_HOST + env(
    "DJANGO_ALLOWED_HOSTS",
    default=".ninibet.co.ke",
).split(",")

# DATABASES
DATABASES["default"]["CONN_MAX_AGE"] = env.int("CONN_MAX_AGE", default=60)  # F405

# SECURITY
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

SECURE_SSL_REDIRECT = env.bool("DJANGO_SECURE_SSL_REDIRECT", default=True)

SESSION_COOKIE_SECURE = True

CSRF_COOKIE_SECURE = True

SECURE_HSTS_SECONDS = 518400

SECURE_HSTS_INCLUDE_SUBDOMAINS = env.bool(
    "DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS",
    default=True,
)

SECURE_HSTS_PRELOAD = env.bool("DJANGO_SECURE_HSTS_PRELOAD", default=True)

SECURE_CONTENT_TYPE_NOSNIFF = env.bool(
    "DJANGO_SECURE_CONTENT_TYPE_NOSNIFF",
    default=True,
)

SECURE_REDIRECT_EXEMPT = [r"^ht/$"]

# STORAGES AND STATIC CONFIG
INSTALLED_APPS += ["storages"]  # F405

AWS_ACCESS_KEY_ID = env("DJANGO_AWS_ACCESS_KEY_ID")

AWS_SECRET_ACCESS_KEY = env("DJANGO_AWS_SECRET_ACCESS_KEY")

AWS_STORAGE_BUCKET_NAME = env("DJANGO_AWS_STORAGE_BUCKET_NAME")

AWS_QUERYSTRING_AUTH = False

aws_expiry = 60 * 60 * 24 * 7

AWS_S3_OBJECT_PARAMETERS = {
    "CacheControl": f"max-age={aws_expiry}, s-maxage={aws_expiry}, must-revalidate",
}

AWS_S3_MAX_MEMORY_SIZE = env.int(
    "DJANGO_AWS_S3_MAX_MEMORY_SIZE",
    default=100_000_000,  # 100MB
)

AWS_S3_REGION_NAME = env("DJANGO_AWS_S3_REGION_NAME", default=None)

AWS_S3_CUSTOM_DOMAIN = env("DJANGO_AWS_S3_CUSTOM_DOMAIN", default=None)

aws_s3_domain = AWS_S3_CUSTOM_DOMAIN or f"{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com"

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

MEDIA_URL = f"https://{aws_s3_domain}/media/"

# CORS
if PROJECT_ENVIRONMENT == "Dev":
    CORS_ALLOW_ALL_ORIGINS = True
    CORS_ALLOWED_ORIGINS = [
        *CORS_ALLOWED_ORIGINS,
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]
