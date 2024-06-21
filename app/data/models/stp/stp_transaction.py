from django.db import models

from app.data.choices.stp.stp_transactions import STPTransactionTypes
from app.data.models.base import Deletable
from app.data.models.base import Identifiable


class STPTransaction(Deletable, Identifiable):
    """
    STP Transaction table, to hold information about
    all transactions related specifically to STP,
    some rows will be redundant with the Rounds table
    fields:
        account_id: uuid the associated user's uuid
        operatorTransactionId: uuid auto generated, primary key
        transactionId: str identifier passed to us by stp
    """

    account_id = models.UUIDField(editable=False)
    transaction_id = models.CharField(max_length=254, editable=False, unique=True)
    transaction_type = models.CharField(
        max_length=10,
        editable=False,
        choices=[(tag, tag.value) for tag in STPTransactionTypes],
    )
    timestamp = models.DateTimeField(auto_now=True)
    game_id = models.CharField(max_length=254, editable=False)
    game_kind = models.CharField(max_length=254, editable=False)
    game_variant = models.CharField(max_length=254, editable=False)
    game_play_id = models.CharField(max_length=254, editable=False)
    stake = models.JSONField(default=dict)
    stake_amount = models.IntegerField(null=True)
    payout = models.JSONField(default=dict)
    payout_amount = models.IntegerField(null=True)
    payout_factor = models.DecimalField(null=True, max_digits=10, decimal_places=3)
    balance = models.IntegerField()
    reverted = models.BooleanField(default=False)
    is_free_round = models.BooleanField(default=False, null=True)
    free_round_condition = models.JSONField(default=dict, null=True)
