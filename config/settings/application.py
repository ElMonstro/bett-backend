"""Application Specific Settings."""

from datetime import timedelta

import environ

env = environ.Env()

# USER MODEL
AUTH_USER_MODEL = "data.User"

# AUTHENTICATION
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = LOGIN_REDIRECT_URL

# REST FRAMEWORK
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework.authentication.SessionAuthentication",
        "rest_framework.authentication.TokenAuthentication",
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 25,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=45),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=30),
}


# SPECTACULAR SETTINGS
SPECTACULAR_SETTINGS = {
    "TITLE": "Ninibet API",
    "DESCRIPTION": "Ninibet HQ API",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SWAGGER_UI_DIST": "SIDECAR",
    "SWAGGER_UI_FAVICON_HREF": "SIDECAR",
    "REDOC_DIST": "SIDECAR",
    "SERVE_PERMISSIONS": ["app.interfaces.api.permissions.APIAccessPermission"],
    "SERVERS": [
        {"url": "https://dev.api.ninibet.co.ke", "description": "Test server"},
        {"url": "https://api.ninibet.co.ke", "description": "Production server"},
    ],
}


# CORS
CORS_ALLOWED_ORIGINS = [
    "https://ninibet.co.ke",
    "https://api.ninibet.co.ke",
    "https://dev.ninibet.co.ke",
    "https://dev.api.ninibet.co.ke",
]

# CONSUMERS CONFIG
CONSUMERS_CONFIG = [
    {
        "worker": "hello_worker",
        "callback": "app.application.messaging.examples.hello_greetings",
    },
]

## STP CONFIGURATIONS
STP_WHITELIST_IPS = env.str("STP_WHITELIST_IPS", default="")  #
# a list of whitelisted comma separated ip addresses provided by STP
