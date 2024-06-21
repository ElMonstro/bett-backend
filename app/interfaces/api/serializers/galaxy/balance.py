import logging
from datetime import timedelta

from django.utils import timezone

from app.application.repository import WalletRepository
from app.data.models.stp import STPToken

from .signatures import ToKenSignature

logger = logging.getLogger(__name__)


class BalanceService:
    @staticmethod
    def get_balance(request_data, serializer_class, user):
        try:
            # Instantiate the serializer with the request data
            serializer = serializer_class(data=request_data)
            serializer.is_valid(raise_exception=True)

            # Get the validated payload data from the serializer
            validated_data = serializer.validated_data

            # Generate the signature
            operator_id = validated_data["operator_id"]
            secret_key = validated_data["secret_key"]
            token = validated_data["token"]
            currency_id = validated_data["currencyId"]
            player_id = validated_data["playerId"]

            logger.info("Fetching token for player %s", player_id)
            # Check if token is valid
            db_token = STPToken.objects.filter(token=token).select_related("user").first()
            if not db_token:
                logger.warning("Session not found for token %s", token)
                return None, 2, "Session Not Found"

            # Check if token has expired
            if db_token.expiry < timezone.now():
                logger.warning("Session expired for token %s", token)
                return None, 3, "Session Expired"

            user = db_token.user

            if str(user.id) != player_id:
                logger.warning("Wrong player id: expected %s, got %s", user.id, player_id)
                return None, 4, "Wrong Player id"

            logger.info("Fetching wallet info for user %s", user.id)
            balance = WalletRepository.get_wallet_info(user)

            # Extend session by 30 minutes
            db_token.expiry = timezone.now() + timedelta(minutes=30)
            db_token.save()

            # Generate response signature
            token_signature = ToKenSignature()
            response_timestamp = timezone.now().strftime("%Y%m%d%H%M%S%f")[:-2]
            message = f"{response_timestamp}{operator_id}"
            response_signature = token_signature.generate_signature(message, secret_key)

            response_data = {
                "timestamp": response_timestamp,
                "signature": response_signature,
                "errorCode": 1,
                "balance": balance[0],
                "currencyId": currency_id,
            }

            logger.info("Successfully fetched balance for user {user.id}")
            return response_data, 1, "Success"  # noqa: TRY300
        except Exception as e:
            logger.exception("Error in get_balance: %s", e)  # noqa: TRY401
            raise
