from django.db import models

from app.data.models import User
from app.data.models.base import BaseModel


class GalaxsysItem(BaseModel):
    """
    Represents an item in the Galaxsys transaction
    attrs:
        balance: DecimalField, user's wallet balance after the transaction is completed
    """

    player = models.ForeignKey(to=User, on_delete=models.CASCADE)
    game_id = models.IntegerField(null=True)
    round_id = models.CharField(max_length=255)
    tx_id = models.CharField(max_length=255, unique=True, null=False)
    original_tx_id = models.CharField(max_length=255, blank=True, default="")
    operation_type = models.IntegerField(default=2)
    currency_id = models.CharField(max_length=255)
    bet_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True)
    win_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True)
    change_balance = models.BooleanField(default=True)
    ignore_expiry = models.BooleanField(default=False)
    bonus_ticket_id = models.CharField(max_length=255, blank=True)
    info = models.CharField(max_length=255)
    metadata = models.CharField(max_length=255, blank=True, default="", null=True)
    is_combine_rounds = models.BooleanField(default=False, null=True)
    balance = models.DecimalField(max_digits=14, decimal_places=2, blank=True, null=True)
    reverted = models.BooleanField(default=False, null=True)

