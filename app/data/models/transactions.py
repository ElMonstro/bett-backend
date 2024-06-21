from django.db import models

from app.data.choices.transactions import TransactionStatuses
from app.data.models.base import BaseModel
from app.data.models.users import User


class Transaction(BaseModel):
    """
    Transaction model class holds information about transactions
    that take place in the system.
    Attrs:
        user_id: foreign key to the user who made the transaction
        amount: the amount of money involved in the transaction
        transaction_type: the type of transaction (credit or debit)
        currency: the currency of the transaction
        reference: a reference to the transaction, provided by chapa/santim
        status: the status of the transaction (pending, completed, failed)
        other fields inherited from BaseModel
    """

    TRANSACTION_TYPES = [
        ("CREDIT", "Credit"),
        ("DEBIT", "Debit"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    bank_code = models.CharField(max_length=56)
    reference = models.CharField(max_length=56)
    status = models.CharField(
        max_length=56, choices=TransactionStatuses, default=TransactionStatuses.PENDING
    )
    type = models.CharField(max_length=56, choices=TRANSACTION_TYPES)
    account_number = models.CharField(max_length=128)
    currency = models.CharField(max_length=10)
