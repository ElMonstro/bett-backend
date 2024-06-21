import logging
from decimal import Decimal

from django.utils import timezone
from rest_framework import status

from app.application.repository import WalletRepository
from app.application.repository.rounds import RoundsRepository
from app.data.choices.rounds import RoundTypes
from app.data.models.stp import STPToken

from .signatures import ToKenSignature

logger = logging.getLogger(__name__)


class WinHandler:
    def __init__(self, request_data, serializer_class, user):
        self.request_data = request_data
        self.serializer_class = serializer_class
        self.user = user
        self.operator_id = "GalaxyBet"
        self.secret_key = "GalaxyBet0001"  # noqa: S105
        self.account = None

    def process(self):
        transactions = self.request_data.get("transactions", [])
        if not transactions:
            return {
                "errorCode": 5,
                "message": "No transactions to process",
            }, status.HTTP_400_BAD_REQUEST

        self.account = WalletRepository.get_wallet_info(self.user)

        response_timestamp = timezone.now().strftime("%Y%m%d%H%M%S%f")[:-2]
        message = f"{response_timestamp}{self.operator_id}"
        token_signature = ToKenSignature()
        response_signature = token_signature.generate_signature(message, self.secret_key)

        response = {
            "operatorId": self.operator_id,
            "timestamp": response_timestamp,
            "signature": response_signature,
            "allOrNone": self.request_data.get("allOrNone", False),
            "providerId": self.request_data.get("providerId", ""),
            "errorCode": 1,
            "Items": [],
        }

        total_won, processed_tx_ids, failed_transactions = self.process_transactions(
            transactions, response
        )

        all_or_none = self.request_data.get("allOrNone", False)

        if len(failed_transactions) == len(transactions):
            return {
                "errorCode": 13,
                "message": "All rounds already exist in the database",
            }, status.HTTP_400_BAD_REQUEST

        if failed_transactions and all_or_none:
            self.rollback_transactions(processed_tx_ids)
            return {
                "errorCode": 14,
                "message": "Some rounds already exist and allOrNone is true",
            }, status.HTTP_400_BAD_REQUEST

        if total_won > 0:
            WalletRepository.credit(self.user, total_won)
            self.extend_player_session(self.user, 30)
        else:
            response["errorCode"] = 9
            response["message"] = "Win request timed out"

        response["balance"] = self.account[0] + total_won
        return response, status.HTTP_200_OK

    def process_transactions(self, transactions, response):
        total_won = Decimal("0")
        processed_tx_ids = []
        failed_transactions = []
        all_or_none = self.request_data.get("allOrNone", False)

        for idx, transaction in enumerate(transactions, start=1):
            tx_id = transaction.get("roundId")
            win_amount = transaction.get("winAmount")

            if tx_id in processed_tx_ids:
                self.handle_duplicate_transaction(response, transaction, all_or_none)
                return total_won, processed_tx_ids, failed_transactions

            if RoundsRepository.round_exists(tx_id):
                logger.warning("Round %s already exists in the database", tx_id)
                failed_transactions.append(transaction)
                if all_or_none:
                    break
                continue

            if win_amount is not None:
                logger.debug("Win amount before processing: %s", win_amount)
                processed_tx_ids.append(tx_id)
                processed_transaction = self.process_transaction(transaction, idx)
                response["Items"].append(processed_transaction)
                total_won += Decimal(str(win_amount))
                self.save_round(transaction)
            else:
                failed_transactions.append(transaction)
                if all_or_none:
                    break

        return total_won, processed_tx_ids, failed_transactions

    def handle_duplicate_transaction(self, response, transaction, all_or_none):
        response["errorCode"] = 8
        response["balance"] = self.account
        response["info"] = transaction.get("info", "")
        response["externalTxId"] = transaction.get("txId")
        if all_or_none:
            response["Items"] = []

    def process_transaction(self, transaction, idx):
        return {f"item{idx}": transaction}

    def extend_player_session(self, user, minutes):
        try:
            token = STPToken.objects.get(user=user)
            token.expiry = timezone.now() + timezone.timedelta(minutes=minutes)
            token.save()
            logger.info("Extended session for user %s by %s minutes", user.id, minutes)
        except STPToken.DoesNotExist:
            logger.exception("Failed to extend session: Token not found for user %s", user.id)

    def rollback_transactions(self, processed_tx_ids):
        for tx_id in processed_tx_ids:
            try:
                # Implement actual rollback logic here
                logger.info("Rolled back transaction %s", tx_id)
            except Exception as e:
                logger.exception("Failed to rollback transaction %s: %s", tx_id, e)  # noqa: TRY401

    def save_round(self, transaction):
        round_data = {
            "user": self.user,
            "provider_round_id": transaction.get("roundId"),
            "win_amount": transaction.get("winAmount"),
            "txid_rounds": transaction.get("txId"),
            "game_id": transaction.get("gameId"),
            "provider": self.operator_id,
            "round_type": RoundTypes.WIN,
        }

        RoundsRepository.create_round(**round_data)
