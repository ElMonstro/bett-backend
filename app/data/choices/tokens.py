from django.db import models
from django.utils.translation import gettext_lazy as _


class Tokens(models.TextChoices):
    """Token type choices."""

    USER_REGISTRATION = "USER_REGISTRATION", _("User registration")
    PASSWORD_RESET = "PASSWORD_RESET", _("Password reset")
