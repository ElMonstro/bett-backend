from django.db import models

from app.data import choices
from app.data.models import User
from app.data.models.base import BaseModel


class Round(BaseModel):
    """
    Represents a round of a game.
    used to save rounds across all game providers we've integrated with
    Attrs:
        provider_round_id = Unique identifier for the round from the provider
    """

    provider_round_id = models.CharField(max_length=255)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    bet_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True)
    win_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True)
    game_id = models.CharField(max_length=255)
    txid_rounds = models.TextField(null=True, blank=True)  # noqa: DJ001
    provider = models.CharField(max_length=255)
    # round_type = models.CharField(max_length=10, choices=choices.RoundTypes)
    refund_amount = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True, default=0
    )
