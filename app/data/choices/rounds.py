from django.db import models
from django.utils.translation import gettext_lazy as _


class RoundTypes(models.TextChoices):
    """Transfer types

    Choices:
        BET: Bet round
        WIN: Win round
        ROLLBACK: Rolls back earlier transfer
    """

    WIN = "WIN", _("Win")
    BET = "BET", _("Bet")
    ROLLBACK = "ROLLBACK", _("Rollback")
    FREE_ROUND = "FREE_ROUND", _("Freeround")
