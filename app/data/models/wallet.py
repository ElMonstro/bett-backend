from django.db import models

from app.data.models import User
from app.data.models.base import Auditable
from app.data.models.base import Identifiable


class UserWallet(Identifiable, Auditable):
    """
    represents the user's wallet in our system,
    fields:
        user: the user to whom the wallet belongs
        balance: the balance of the wallet
        updated_at(inherited from Auditable): the date and time the wallet
        balance was updated
    """

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    balance = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    bonus_balance = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    def __str__(self):
        return str(self.user.phone_number)
