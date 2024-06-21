# ruff: noqa: F405

from .base import *  # noqa: F403

# SECRET
# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = env("DJANGO_SECRET_KEY")

# DEBUG
# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

# ALLOWED HOSTS
ALLOWED_HOSTS = ["*"]

# CACHES
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "",
    },
}

# APPLICATIONS
INSTALLED_APPS += ["debug_toolbar"]

# MIDDLEWARE
MIDDLEWARE += ["debug_toolbar.middleware.DebugToolbarMiddleware"]

# DEBUG TOOLBAR
DEBUG_TOOLBAR_CONFIG = {
    "DISABLE_PANELS": ["debug_toolbar.panels.redirects.RedirectsPanel"],
    "SHOW_TEMPLATE_CONTEXT": True,
}

INTERNAL_IPS = ["127.0.0.1", "10.0.2.2"]
if env("USE_DOCKER", default="no") == "yes":
    import socket

    hostname, addresses, ips = socket.gethostbyname_ex(socket.gethostname())
    INTERNAL_IPS += [".".join(ip.split(".")[:-1] + ["1"]) for ip in ips]
    try:
        hostname, addresses, ips = socket.gethostbyname_ex("node")
        INTERNAL_IPS.extend(ips)
    except socket.gaierror:
        # The node container isn't started (yet?)
        pass

# CELERY
CELERY_TASK_EAGER_PROPAGATES = True

# WHITENOISE
INSTALLED_APPS = ["whitenoise.runserver_nostatic", *INSTALLED_APPS]

# SPECTACULAR
SPECTACULAR_SETTINGS["SERVERS"] = [
    {"url": "http://127.0.0.1:8000/", "description": "Local server"},
    *SPECTACULAR_SETTINGS["SERVERS"],
]
