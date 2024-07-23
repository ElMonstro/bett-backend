from django.db import transaction
from django.db.models import F
from django.utils import timezone

from app.application.repository.base import IRepository
from app.data.models.wallet import UserWallet


class WalletRepository(IRepository):
    """
    Abstraction layer for accessing User Wallet objects
    central point for writing and reading from the UserWallet table.

    """

    model = UserWallet

    @classmethod
    def get_wallet_info(cls, user):
        wallet = cls.model.objects.filter(user=user).values("balance", "updated_at").first()
        if wallet is None:
            msg = "User wallet does not exist"
            raise ValueError(msg)
        return wallet.get("balance"), wallet.get("updated_at")

    @classmethod
    def get_wallet_bonus(cls, user):
        wallet = cls.model.objects.filter(user=user).values("bonus_balance", "updated_at").first()
        if wallet is None:
            msg = "User wallet does not exist"
            raise ValueError(msg)
        return wallet.get("bonus_balance"), wallet.get("updated_at")

    @classmethod
    @transaction.atomic
    def credit(cls, user, amount):
        if amount is None or amount < 0:
            msg = "Credit amount cannot be less than 0"
            raise ValueError(msg)
        try:
            wallet = cls.model.objects.select_for_update().get(user=user)
            wallet.balance = F("balance") + amount
            wallet.updated_at = timezone.now()
            wallet.save()
            wallet.refresh_from_db()
            # TODO log this transaction

        except cls.model.DoesNotExist as e:
            msg = "User wallet does not exist"
            raise ValueError(msg) from e
        else:
            return wallet.balance, wallet.updated_at
        # TODO

    @classmethod
    @transaction.atomic
    def debit(cls, user, amount):
        if amount is None or amount < 0:
            msg = "Debit amount cannot be less than 0"
            raise ValueError(msg)
        try:
            wallet = cls.model.objects.select_for_update().get(user=user)
            if wallet.balance < amount:
                msg = "Insufficient funds"
                raise ValueError(msg)
            wallet.balance = F("balance") - amount
            wallet.updated_at = timezone.now()
            wallet.save()
            wallet.refresh_from_db()
            # TODO log this transaction

        except cls.model.DoesNotExist as e:
            msg = "User wallet does not exist"
            raise ValueError(msg) from e
        else:
            return wallet.balance, wallet.updated_at

    @classmethod
    def get_bonus_balance(cls, user):
        wallet = cls.model.objects.filter(user=user).values("bonus_balance").first()
        if wallet is None:
            msg = "User wallet does not exist"
            raise ValueError(msg)
        return wallet.get("bonus_balance")

    @classmethod
    def get_player_account(cls, user):
        return cls.model.objects.get(user=user)

    @classmethod
    @transaction.atomic
    def add_bonus_balance(cls, user, amount):
        wallet = cls.model.objects.select_for_update().get(user=user)
        wallet.bonus_balance = F("bonus_balance") + amount
        wallet.save()
        wallet.refresh_from_db()
        return wallet.bonus_balance

    @classmethod
    @transaction.atomic
    def deduct_bonus_balance(cls, user, amount):
        wallet = cls.model.objects.select_for_update().get(user=user)
        if wallet.bonus_balance < amount:
            msg = "Insufficient bonus balance"
            raise ValueError(msg)
        wallet.bonus_balance = F("bonus_balance") - amount
        wallet.save()
        wallet.refresh_from_db()
        return wallet.bonus_balance
