from enum import Enum

from django.db import models
from django.utils.translation import gettext_lazy as _


class TransactionSources(models.TextChoices):
    """Choices for transaction source types.

    Choices:
        DEPOSIT: Deposit document.
        WITHDRAW: Withdraw document.
        TRANSFER: Transfer source document.
    """

    DEPOSIT = "DEPOSIT", _("Deposit")
    WITHDRAWAL = "WITHDRAWAL", _("Withdrawal")
    TRANSFER = "TRANSFER", _("Transfer")
    BET = "BET", _("Bet")


class SourcePrefixes(Enum):
    """Source prefixes."""

    DEPOSIT = "DEP"
    WITHDRAWAL = "WTH"
    TRANSFER = "TRF"
    BET = "BET"


class TransactionStatuses(models.TextChoices):
    """Choices for transaction statuses.

    Choices:
        PENDING: Transaction is pending.
        COMPLETED: Transaction is completed.
        FAILED: Transaction failed.
    """

    PENDING = "PENDING", _("Pending")
    COMPLETED = "COMPLETED", _("Completed")
    FAILED = "FAILED", _("Failed")
