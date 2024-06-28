import logging
import os
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework import status

from app.application.repository import WalletRepository
from app.application.repository.rounds import RoundsRepository
from app.data.choices.rounds import RoundTypes
from app.data.models.stp import STPToken

from .signatures import ToKenSignature

logger = logging.getLogger(__name__)


class BetHandler:
    def __init__(self, request_data, serializer_class, user):
        self.request_data = request_data
        self.serializer_class = serializer_class
        self.user = user
        self.processed_transactions = {}
        self.account = None
        self.operator_id = "GalaxyBet"
        self.secret_key = os.environ.get("SECRET_KEY", "GalaxyBet0001")
        self.balance = None

    def validate_token(self, token):
        try:
            db_token = STPToken.objects.select_related("user").get(token=token)
        except STPToken.DoesNotExist:
            logger.warning("Session not found for token %s", token)
            return None, {"errorCode": 2, "message": "Session Not Found"}

        if db_token.expiry < timezone.now():
            logger.warning("Session expired for token %s", token)
            return None, {"errorCode": 3, "message": "Session Expired"}

        return db_token.user, None

    def create_response(self, all_or_none, provider_id):
        response_timestamp = timezone.now().strftime("%Y%m%d%H%M%S%f")[:-2]
        message = f"{response_timestamp}{self.operator_id}"
        token_signature = ToKenSignature()
        response_signature = token_signature.generate_signature(message, self.secret_key)

        return {
            "operatorId": self.operator_id,
            "timestamp": response_timestamp,
            "signature": response_signature,
            "allOrNone": all_or_none,
            "providerId": provider_id,
            "errorCode": 1,
            "Items": [],
        }

    def save_round(self, transaction):
        round_data = {
            "user": self.user,
            "provider_round_id": transaction.get("roundId"),
            "bet_amount": transaction.get("betAmount"),
            "txid_rounds": transaction.get("txId"),
            "game_id": transaction.get("gameId"),
            "provider": self.operator_id,
            "round_type": RoundTypes.BET,
        }
        RoundsRepository.create_round(**round_data)

    @transaction.atomic
    def process(self):  # noqa: PLR0911
        transactions = self.request_data.get("transactions", [])
        if not transactions:
            return {
                "errorCode": 5,
                "message": "No transactions to process",
            }, status.HTTP_400_BAD_REQUEST

        first_transaction = transactions[0]
        token = first_transaction.get("token")

        user, error_response = self.validate_token(token)
        if error_response:
            return error_response, status.HTTP_400_BAD_REQUEST

        self.user = user
        self.account = WalletRepository.get_wallet_info(self.user)
        self.balance = self.account[0]

        all_or_none = self.request_data.get("allOrNone", False)
        provider_id = self.request_data.get("providerId", "")
        response = self.create_response(all_or_none, provider_id)

        total_bet, processed_tx_ids, failed_transactions = self.process_transactions(
            transactions, all_or_none, response
        )

        if len(failed_transactions) == len(transactions):
            return {
                "errorCode": 8,
                "message": "All rounds already exist in the database",
            }, status.HTTP_400_BAD_REQUEST

        if failed_transactions and all_or_none:
            self.rollback_transactions(processed_tx_ids)
            return {
                "errorCode": 14,
                "message": "Some rounds already exist and allOrNone is true",
            }, status.HTTP_400_BAD_REQUEST

        if total_bet > 0:
            if self.balance > 0 and self.balance >= total_bet:
                try:
                    WalletRepository.debit(self.user, total_bet)
                    self.extend_player_session(self.user, 30)
                except ValueError:
                    logger.exception("Error processing bet")
                    return {
                        "errorCode": 11,
                        "message": "Internal server error",
                    }, status.HTTP_500_INTERNAL_SERVER_ERROR
            else:
                return {
                    "errorCode": 12,
                    "message": "Insufficient balance",
                }, status.HTTP_400_BAD_REQUEST
        else:
            return {
                "errorCode": 9,
                "message": "Win request timed out",
            }, status.HTTP_400_BAD_REQUEST

        response["balance"] = self.balance - total_bet
        return response, status.HTTP_200_OK

    def process_transactions(self, transactions, all_or_none, response):
        total_bet = Decimal("0")
        processed_tx_ids = []
        failed_transactions = []

        for idx, transaction in enumerate(transactions, start=1):  # noqa: F402
            tx_id = transaction.get("roundId")
            bet_amount = transaction.get("betAmount")

            if tx_id in processed_tx_ids:
                self.handle_duplicate_transaction(response, transaction, all_or_none)
                return total_bet, processed_tx_ids, failed_transactions

            if RoundsRepository.round_exists(tx_id):
                logger.warning("Transaction %s Already Exists", str(tx_id))
                failed_transactions.append(transaction)
                if all_or_none:
                    break
                continue

            if bet_amount is not None:
                logger.debug("Bet amount before processing: %s", bet_amount)
                processed_tx_ids.append(tx_id)
                processed_transaction = self.process_transaction(transaction, idx)
                response["Items"].append(processed_transaction)
                total_bet += Decimal(str(bet_amount))
                self.save_round(transaction)
            else:
                failed_transactions.append(transaction)
                if all_or_none:
                    break

        return total_bet, processed_tx_ids, failed_transactions

    def handle_duplicate_transaction(self, response, transaction, all_or_none):
        response["errorCode"] = 8
        response["balance"] = self.account
        response["info"] = transaction.get("info", "")
        response["externalTxId"] = transaction.get("txId")
        if all_or_none:
            response["Items"] = []

    def process_transaction(self, transaction, idx):
        return {
            f"item{idx}": {
                "txId": transaction["txId"],
                "betAmount": transaction["betAmount"],
                "status": "processed",
            }
        }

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
