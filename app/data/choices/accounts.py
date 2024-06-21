from enum import Enum

from django.db import models
from django.utils.translation import gettext_lazy as _


class HeadingNumbers(Enum):
    """Enumeration of account heading numbers.

    This enumeration represents the predefined numbers for different types of
    account headings.
    """

    ASSET = "100"
    LIABILITY = "200"
    REVENUE = "400"
    EXPENSE = "500"


class HeadingType(models.TextChoices):
    """Choices for account heading types.

    The heading type is used to group accounts into categories.
    """

    ASSET = "ASSET", _("Asset")
    LIABILITY = "LIABILITY", _("Liability")
    REVENUE = "REVENUE", _("Revenue")
    EXPENSE = "EXPENSE", _("Expense")


class BalanceType(models.TextChoices):
    """Choices for account balance types.

    The balance type is derived from the account type.
    """

    DEBIT = "DEBIT", _("Debit")
    CREDIT = "CREDIT", _("Credit")


class AccountIdentifier(models.TextChoices):
    """Choices for account identifiers.

    The account identifier is used to identify the account. All accounts are derived from the
    account identifier.
    """

    # Assets
    CASH = "CASH", _("Cash Account")
    # Liability
    PLAYER = "PLAYER", _("Player Account")
    BETS = "BETS", _(message="Bets Account")
    # Revenue
    BET_REVENUE = "BET_REVENUE", _(message="Bet Revenue")
    # Expense
    BET_LOSSES = "BET_LOSSES", _("Bet Losses")


class IdentifierCodes(Enum):
    """Identifier codes."""

    # Assets
    CASH = 110
    # Liabilities
    PLAYER = 210
    BETS = 220
    # Revenue
    BET_REVENUE = 410
    # Expense
    BET_LOSSES = 510


class AccountNaming(Enum):
    """Names and descriptions of various types of accounts used in the system."""

    ASSET_HEADING = "Assets"
    LIABILITY_HEADING = "Liabilities"
    REVENUE_HEADING = "Revenue"
    EXPENSE_HEADING = "Expenses"

    CASH = "Cash Account"
    CASH_DESCRIPTION = (
        "Records cash inflows from player deposits and outflows from player withdrawals."
    )
    PLAYER_CONTROL = "Players Control Account"
    PLAYER_CONTROL_DESCRIPTION = "Summary account of individual player's accounts."
    BETS = "Bets Account"
    BETS_DESCRIPTION = "Temporarily holds the bet amounts until the outcome of the bets is known."
    BET_REVENUE = "Bet Revenue Account"
    BET_REVENUE_DESCRIPTION = (
        "Records the revenue generated from betting activities (customer losses)."
    )
    BET_LOSSES = "Bet Losses Account"
    BET_LOSSES_DESCRIPTION = "Tracks the expenses incurred from paying out customer winnings."
    PLAYER = "{name} Account"
    PLAYER_DESCRIPTION = (
        "Tracks {name}'s account balance, reflecting deposits, winnings, and bets. "
    )
