from django.db import models
from django.utils.translation import gettext_lazy as _


class NotificationMedium(models.TextChoices):
    """Choices for the notifications.

    Attributes:
        SMS (str): via SMS
        EMAIL (str): via Email
        FCM (str): via FCM
    """

    EMAIL = "EMAIL", _("Email")
    SMS = "SMS", _("SMS")
    FCM = "FCM", _("FCM")
