from django.db import IntegrityError
from django.db import transaction
from django.utils import timezone

from app.application.repository import RoundsRepository
from app.application.repository.base import IRepository
from app.application.repository.wallets import WalletRepository
from app.application.utils.loggers import AppLogger
from app.data import choices
from app.data.choices.stp.stp_transactions import STPTransactionTypes
from app.data.models.stp import STPTransaction

LOGGER = AppLogger(__name__)


class STPTransactionRepository(IRepository):
    """
    abstraction layer for accessing STPTransaction objects
    central point for writing and reading from the STPTransactions table
    """

    model = STPTransaction

    @classmethod
    @transaction.atomic
    def create_stp_transaction(cls, user, **kwargs):
        transaction_type = kwargs.get("transaction_type")

        if transaction_type == STPTransactionTypes.DEBIT.value:
            stake_amount = kwargs.get("stake_amount")
            balance, updated_at = WalletRepository.debit(user, (stake_amount / 100))
            bet_amount = stake_amount
            win_amount = None
        elif transaction_type == STPTransactionTypes.CREDIT.value:
            payout_amount = kwargs.get("payout_amount")
            balance, updated_at = WalletRepository.credit(user, (payout_amount / 100))
            bet_amount = None
            win_amount = payout_amount
        else:
            msg = "invalid transaction type"
            raise ValueError(msg)

        try:
            transaction = cls.model.objects.create(
                account_id=user.id,
                balance=balance,
                occurred_at=timezone.now(),
                **kwargs,
            )

            if transaction_type == STPTransactionTypes.CREDIT.value:
                # is a win transaction, fetch the round in rounds table and associate it
                # With this win.
                # round = RoundsRepository.
                bet_round = RoundsRepository.get_by_provider_round_id(kwargs.get("game_play_id"))
                if bet_round:
                    bet_round.win_amount = win_amount / 100
                    bet_round.save()
                else:
                    msg = f" STP bet Round with provider_round_id {kwargs.get('game_play_id')} not found"
                    LOGGER.exception(msg)
            elif transaction_type == STPTransactionTypes.DEBIT.value:
                # is a bet transaction, create a new bet round in rounds table
                RoundsRepository.create_round(
                    user=user,
                    provider_round_id=kwargs.get("game_play_id"),
                    win_amount=win_amount / 100 if win_amount else None,
                    bet_amount=bet_amount / 100 if bet_amount else None,
                    game_id=kwargs.get("game_id"),
                    provider="stp",
                    # round_type=(
                    #     choices.RoundTypes.BET
                    #     if transaction_type == STPTransactionTypes.DEBIT.value
                    #     else choices.RoundTypes.WIN
                    # ),
                    occurred_at=timezone.now(),
                )
                LOGGER.info(
                    f"***** Created new bet round with provider round id: {kwargs.get('game_play_id')}"
                )

        except IntegrityError as e:
            msg = "duplicate transaction id"
            raise ValueError(str(e)) from e
        else:
            return transaction.timestamp, transaction.identifier, int(balance * 100), updated_at

    @classmethod
    @transaction.atomic
    def get_stp_transaction_by_id(cls, transaction_id):
        return cls.model.objects.filter(transaction_id=transaction_id).first()

    @classmethod
    @transaction.atomic
    def revert_transaction_for_user(cls, user, transaction_id):
        try:
            transaction = (
                cls.model.objects.select_for_update().filter(transaction_id=transaction_id).get()
            )
            associated_round = RoundsRepository.get_by_provider_round_id(transaction.game_play_id)
            if transaction.account_id != user.id:
                msg = "Invalid transaction id"
                raise ValueError(msg)
            if transaction.reverted:
                msg = "Transaction has already been reverted"
                raise ValueError(msg)
            if transaction.transaction_type == STPTransactionTypes.DEBIT.value:
                balance, updated_at = WalletRepository.credit(
                    user, (transaction.stake_amount / 100)
                )
                associated_round.refund_amount = transaction.stake_amount / 100
                associated_round.save()
                transaction.reverted = True
                transaction.save()
                transaction.refresh_from_db()
                return (
                    transaction.timestamp,
                    transaction.identifier,
                    int(balance * 100),
                    updated_at,
                )
        except cls.model.DoesNotExist as e:
            msg = "Transaction not found"
            raise ValueError(msg) from e
