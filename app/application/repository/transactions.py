from django.db import transaction
from django.utils import timezone

from app.application.repository.base import IRepository
from app.application.repository.wallets import WalletRepository
from app.application.tasks.sms import send_payment_success
from app.application.repository.rounds import RoundsRepository
from app.data.models import Transaction
from app.data.models import UserWallet


class TransactionRepository(IRepository):
    """
    Abstraction layer for accessing Transaction objects
    central point for writing and reading from the Transaction table.
    """

    model = Transaction

    @classmethod
    def get_transactions(cls, user):
        """
        Get all transactions for a user
        :param user: User object
        """
        return cls.model.objects.filter(user=user).values("amount", "timestamp").all()

    @classmethod
    @transaction.atomic
    def transaction_credit(cls, data, user):
        """
        Credit user's wallet
        :param data: dict
        :param user: User object
        :return: Transaction object
        """
        if not data.get("amount") or float(data["amount"]) <= 0:
            msg = "Credit amount must be greater than 0"
            raise ValueError(msg)
        try:
            amount = float(data["amount"])
        except ValueError as exc:
            msg = "Credit amount must be a valid number"
            raise ValueError(msg) from exc

        if amount <= 0:
            msg = "Credit amount must be greater than 0"
            raise ValueError(msg)

        try:
            threshold = 20

            is_first_transaction = cls.is_first_transaction(user)

            # Determine if bonus should be applied
            apply_bonus = is_first_transaction and amount >= threshold

            transaction_obj = cls.model.objects.create(
                amount=data["amount"],
                phone_number=data["phone_number"],
                transaction_id=data["transaction_id"],
                mpesa_receipt=data["mpesa_receipt"],
                transaction_date=data["transaction_date"],
                result_code=data["result_code"],
                timestamp=data["timestamp"],
                occurred_at=timezone.now(),
                created_by=user.id,
                updated_by=user.id,
                user=user,
                type="deposit",
            )

            # Credit user's wallet
            wallet = WalletRepository.credit(user, float(data["amount"]))
            message = f"Hi, Ksh {data['amount']} received, MPESA REF: {data['transaction_id']}."
            message += f" New ninibet balance is Ksh {wallet[0]}."

            # Check eligibility for bonus, but don't award it yet
            if is_first_transaction and amount >= threshold:
                message += f" Play your first round to receive a Ksh {threshold} Freebet/bonus!"
            send_payment_success(data["phone_number"], message)

            return transaction_obj, wallet[0], wallet[1]
        except UserWallet.DoesNotExist as e:
            msg = "User wallet does not exist"
            raise ValueError(msg) from e

    @classmethod
    @transaction.atomic
    def transaction_debit(cls, data, user):
        """
        Debit user's wallet
        :param data: dict
        :param user: User object
        :return: Transaction object
        """
        if not data.get("amount") or float(data["amount"]) <= 0:
            msg = "Transaction amount must be greater than 0"
            raise ValueError(msg)

        try:
            transaction_obj = cls.model.objects.create(
                amount=data["amount"],
                phone_number=data["phone_number"],
                transaction_id=data["transaction_id"],
                mpesa_receipt=data["mpesa_receipt"],
                transaction_date=data["transaction_date"],
                result_code=data["result_code"],
                timestamp=data["timestamp"],
                occurred_at=timezone.now(),
                created_by=user.id,
                updated_by=user.id,
                user=user,
                type="withdraw",
            )

            # Credit user's wallet
            wallet = WalletRepository.debit(user, float(data["amount"]))
            message = f"Hi, Ksh {data['amount']} received, MPESA REF: {data['transaction_id']}."
            message += f" New ninibet balance is Ksh {wallet[0]}."
            send_payment_success(data["phone_number"], message)
            return transaction_obj, wallet[0], wallet[1]
        except UserWallet.DoesNotExist as e:
            msg = "User wallet does not exist"
            raise ValueError(msg) from e

    @classmethod
    def is_first_transaction(cls, user):
        """
        Check if it's the first round for a user.
        :param user: User object
        :return: Boolean indicating if it's the first round
        """
        return not cls.queryset().filter(created_by=user.pk).exists()

    @classmethod
    def is_first_transaction_amount_gte_20(cls, user):
        """
        Check if the user's first transaction amount is greater than or equal to 20.
        :param user: User object
        :return: Boolean indicating if the first transaction amount is >= 20
        """
        first_transaction = cls.queryset().filter(
            created_by=user.pk).order_by("created_at"
                                         ).first()
        threshold = 20
        if first_transaction:
            return first_transaction.amount >= threshold
        return False
