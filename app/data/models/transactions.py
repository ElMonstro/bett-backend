from django.db import models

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

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    phone_number = models.CharField(max_length=128, default="", blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2, null=True)
    transaction_id = models.CharField(max_length=128, default="", blank=True)
    mpesa_receipt = models.CharField(max_length=128, default="", blank=True)
    transaction_date = models.CharField(max_length=128, default="", blank=True)
    result_code = models.CharField(max_length=128, default="", blank=True)
    timestamp = models.CharField(max_length=128, default="", blank=True)
    type = models.CharField(max_length=128, default="", blank=True)
