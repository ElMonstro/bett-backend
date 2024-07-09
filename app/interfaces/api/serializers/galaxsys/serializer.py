from django.conf import settings
from django.utils import timezone

from rest_framework import serializers
from rest_framework.exceptions import APIException

from app.application.repository import UserRepository, WalletRepository
from app.application.utils.loggers import AppLogger
from app.application.utils.tokens import GameToken
from app.data import choices
from app.data.choices.gal.operation_types import BET_OPERATION_TYPES
from app.interfaces.api.serializers.galaxsys.signatures import Signature

LOGGER = AppLogger(__name__)


class UserBalanceInRequest:
    """
    gets the user balance from the token
    """

    def __init__(self):
        self._token = None
        self._user = None
        self.response_data = []

    def set_user_from_item(self, item):
        try:
            self.user = item.get("player_id")
        except Exception as e:
            LOGGER.exception(f"***** Error setting user from item: {e}")
            try:
                self.token = item.get("token")
            except Exception as e:
                LOGGER.exception(f"***** Error setting token from item: {e}")

    @property
    def token(self):
        return self._token

    @property
    def user(self):
        return self._user

    @user.setter
    def user(self, value):
        try:
            user = UserRepository.get_user_by_id(value)
            if not user:
                return
            self._user = user
        except Exception as e:
            raise CustomGalaxsysException(
                detail=f"Wrong Player Id", error_code=4, items=[{
                    "externalTxId": "", "balance": self.player_balance,
                    "info": 11, "errorCode": 4, "metadata": ""
                }]
            ) from None

    @token.setter
    def token(self, value):
        try:
            self._token = GameToken(value, verify=False)
            user_id = self.token.get("user_id")
            self._user = UserRepository.get_user_by_id(user_id)
        except Exception as e:
            raise CustomGalaxsysException(
                detail=f"Session not found", error_code=2
            ) from None

    @property
    def player_balance(self):
        """Get the user account balance from the token.
        Returns:
            data.Wallet: User account instance.
        """
        if not self.user:
            return 0.0
        balance, updated_at = WalletRepository.get_wallet_info(self.user)
        return balance


class CustomGalaxsysException(APIException):
    status_code = 200
    default_error_code = 999

    def __init__(self, detail=None, error_code=None, items=None):
        timestamp = timezone.now().strftime("%Y%m%d%H%M%S%f")
        signature = Signature.generate_signature(operator_id=None, timestamp=timestamp)
        self.detail = {
            "timestamp": timestamp,
            "signature": signature,
            "errorCode": self.default_error_code
        }
        if error_code:
            self.detail["errorCode"] = error_code
        if items is not None:
            self.detail["items"] = items


class DataValidator(serializers.Serializer, UserBalanceInRequest):
    operator_id = serializers.CharField(required=False)
    timestamp = serializers.CharField(required=False)
    signature = serializers.CharField(required=False)
    required_attrs = []

    def __init__(self, *args, **kwargs):
        serializers.Serializer.__init__(self, *args, **kwargs)
        UserBalanceInRequest.__init__(self)

    def validate_bet_game_id(self, item, response):
        game_id = item.get("game_id")
        if game_id:
            if settings.PROJECT_ENVIRONMENT == "Dev":
                game_id = choices.gal.STAGING_GAME_IDS.get(str(game_id))
            else:
                game_id = choices.gal.PROD_GAME_IDS.get(str(game_id))
        if not game_id:
            response.append(
                {
                    "externalTxId": "",
                    "balance": self.player_balance,
                    "metadata": "",
                    "info": item.get("info"),
                    "errorCode": 11,
                }
            )
        return game_id

    def missing_params_validator(self, attrs):
        for attr in self.required_attrs:
            if attr not in attrs:
                raise CustomGalaxsysException(
                    detail=f"Missing required parameter: {attr}", error_code=17
                )
        return True

    def currency_validator(self, currency_id, user_currency_id):
        if currency_id != user_currency_id:
            raise CustomGalaxsysException(
                detail="Wrong Currency Id", error_code=16, items=[{
                    "externalTxId": "", "balance": self.player_balance,
                    "info": 11, "errorCode": 16, "metadata": ""
                }]
            )
        return True

    def signature_validator(self, operator_id, signature, timestamp):
        """
        Validate the signature of the request
        """
        generated_signature = Signature.generate_signature(operator_id, timestamp)
        if generated_signature != signature:
            raise CustomGalaxsysException(
                detail="Wrong API Credentials", error_code=12, items=[{
                    "externalTxId": "", "balance": self.player_balance,
                    "info": 11, "errorCode": 12, "metadata": ""
                }]
            )
        return True

    def validate_serializer_operator_id(self, operator_id):
        if operator_id != settings.GALAXSYS_OPERATOR_ID:
            raise CustomGalaxsysException(
                detail="Wrong Operator id", error_code=15, items=[{
                    "externalTxId": "", "balance": self.player_balance,
                    "info": 11, "errorCode": 15, "metadata": ""
                }]
            )
        return True

    def validate_serializer_token(self, token, ignore_expiry=False):
        try:
            token = GameToken(token, verify=False)
            self.token = str(token)
        except Exception as e:
            raise CustomGalaxsysException(
                detail=f"Session not found", error_code=2,
                items=[{
                    "externalTxId": "", "balance": self.player_balance,
                    "info": 11, "errorCode": 2, "metadata": ""
                }]
            ) from None
        if ignore_expiry:
            return True
        try:
            token.check_exp()
        except Exception as e:
            raise CustomGalaxsysException(
                detail=f"Session expired", error_code=3,
                items=[{
                    "externalTxId": "", "balance": self.player_balance,
                    "info": 11, "errorCode": 3, "metadata": ""
                }]
            ) from None
        return True

    def to_internal_value(self, data):
        key_mapping = {
            "operatorId": "operator_id",
            "playerId": "player_id",
            "currencyId": "currency_id",
            "gameId": "game_id",
            "roundId": "round_id",
            "providerId": "provider_id",
            "txId": "tx_id",
            "operationType": "operation_type",
            "betAmount": "bet_amount",
            "changeBalance": "change_balance",
            "ignoreExpiry": "ignore_expiry",
            "bonusTicketId": "bonus_ticket_id",
            "IsCombineRounds": "is_combine_rounds",
            "allOrNone": "all_or_none",
            "Items": "items",
            "betTxId": "bet_tx_id",
            "betOperationType": "bet_operation_type",
            "winAmount": "win_amount",
            "winType": "win_type",
            "roundFinished": "round_finished",
            "originalTxId": "original_tx_id",
            "refundRound": "refund_round",
            "changeToken": "change_token",
            "tokenLifeTime": "token_life_time",

        }

        for camel_case, snake_case in key_mapping.items():
            if camel_case in data:
                data[snake_case] = data.pop(camel_case)
        return super().to_internal_value(data)


class AuthSerializer(DataValidator, serializers.Serializer):
    token = serializers.CharField(required=False)
    required_attrs = ["operator_id", "timestamp", "signature", "token"]

    def validate(self, attrs):
        self.missing_params_validator(attrs)
        self.validate_serializer_token(attrs["token"])
        self.validate_serializer_operator_id(attrs["operator_id"])
        self.signature_validator(
            operator_id=attrs["operator_id"],
            signature=attrs["signature"],
            timestamp=attrs["timestamp"],
        )

        return attrs


class GetBalanceSerializer(DataValidator, serializers.Serializer):
    token = serializers.CharField(required=False)
    player_id = serializers.CharField(required=False)
    currency_id = serializers.CharField(required=False)
    required_attrs = ["operator_id", "timestamp", "signature", "token", "player_id", "currency_id"]

    def validate(self, attrs):
        self.missing_params_validator(attrs)
        self.validate_serializer_token(attrs["token"])
        self.validate_serializer_operator_id(attrs["operator_id"])
        self.signature_validator(
            operator_id=attrs["operator_id"],
            signature=attrs["signature"],
            timestamp=attrs["timestamp"],
        )

        return attrs



