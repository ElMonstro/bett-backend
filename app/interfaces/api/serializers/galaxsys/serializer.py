from django.conf import settings
from rest_framework import serializers

from app.application.utils.tokens import GameToken
from app.data.choices.gal.operation_types import BET_OPERATION_TYPES
from app.interfaces.api.serializers.galaxsys.signatures import Signature


class DataValidator(serializers.Serializer):
    operator_id = serializers.CharField(required=False)
    timestamp = serializers.CharField(required=False)
    signature = serializers.CharField(required=False)
    required_attrs = []

    def missing_params_validator(self, attrs):
        for attr in self.required_attrs:
            if attr not in attrs:
                raise serializers.ValidationError(
                    detail={
                        "error_code": 17,
                        "error_message": f"Request Parameter Missing: {attr}",
                    }
                )
        return True

    def currency_validator(self, currency_id, user_currency_id):
        if currency_id != user_currency_id:
            raise serializers.ValidationError(
                {"error_code": 16, "error_message": "Wrong Currency Id"}
            )
        return True

    def signature_validator(self, operator_id, signature, timestamp):
        """
        Validate the signature of the request
        """
        generated_signature = Signature.generate_signature(operator_id, timestamp)
        if generated_signature != signature:
            raise serializers.ValidationError(
                {"error_code": 12, "error_message": "Wrong API Credentials"}
            )
        return True

    def validate_serializer_operator_id(self, operator_id):
        if operator_id != settings.GALAXSYS_OPERATOR_ID:
            raise serializers.ValidationError(
                detail={"error_code": 15, "error_message": "Wrong Operator id"}
            )
        return True

    def validate_serializer_token(self, token):
        try:
            token = GameToken(token, verify=False)
        except Exception:
            raise serializers.ValidationError(
                {"error_code": 2, "error_message": "Session Not Found"}
            ) from None
        try:
            token.check_exp()
        except Exception as e:
            raise serializers.ValidationError(
                {"error_code": 3, "error_message": "Session Expired"}
            ) from e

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
        self.validate_serializer_operator_id(attrs["operator_id"])

        self.signature_validator(
            operator_id=attrs["operator_id"],
            signature=attrs["signature"],
            timestamp=attrs["timestamp"],
        )
        self.validate_serializer_token(attrs["token"])
        return attrs


class GetBalanceSerializer(DataValidator, serializers.Serializer):
    token = serializers.CharField(required=False)
    player_id = serializers.CharField(required=False)
    currency_id = serializers.CharField(required=False)
    required_attrs = ["operator_id", "timestamp", "signature", "token", "player_id", "currency_id"]

    def validate(self, attrs):
        self.missing_params_validator(attrs)
        self.validate_serializer_operator_id(attrs["operator_id"])
        self.signature_validator(
            operator_id=attrs["operator_id"],
            signature=attrs["signature"],
            timestamp=attrs["timestamp"],
        )
        self.validate_serializer_token(attrs["token"])
        return attrs


class BetItemSerializer(DataValidator, serializers.Serializer):
    player_id = serializers.CharField(required=False)
    token = serializers.CharField(required=False)
    game_id = serializers.IntegerField(required=False)
    round_id = serializers.CharField(required=False)
    tx_id = serializers.CharField(required=False)
    operation_type = serializers.IntegerField(required=False)
    currency_id = serializers.CharField(required=False)
    bet_amount = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)
    change_balance = serializers.BooleanField(required=False)
    ignore_expiry = serializers.BooleanField(required=False, default=False)
    bonus_ticket_id = serializers.CharField(required=False, allow_blank=True)
    info = serializers.CharField(required=False, allow_blank=True)
    metadata = serializers.CharField(required=False, allow_blank=True)
    is_combine_rounds = serializers.BooleanField(required=False, default=False)

    required_attrs = [
        "currency_id",
        "token",
        "player_id",
        "game_id",
        "round_id",
        "tx_id",
        "operation_type",
        "bet_amount",
        "change_balance",
        "ignore_expiry",
        "info",
    ]

    def validate_serializer_operation_type(self, operation_type):
        if BET_OPERATION_TYPES.get(operation_type) is None:
            raise serializers.ValidationError(
                {"error_code": 19, "error_message": "Incorrect Operation Type"}
            )

    def validate_player_from_token(self, token, player_id):
        if self.context["token_users"].get(token):
            if str(self.context["token_users"][token].id) != player_id:
                raise serializers.ValidationError(
                    {"error_code": 4, "error_message": "Wrong Player Id"}
                )

    def validate(self, attrs):
        self.missing_params_validator(attrs)
        return attrs

    def to_internal_value(self, attrs):
        return super().to_internal_value(attrs)


class BetTransactionSerializer(DataValidator, serializers.Serializer):
    all_or_none = serializers.BooleanField(required=False, default=False)
    provider_id = serializers.IntegerField(required=False)
    items = BetItemSerializer(many=True, required=False)

    required_attrs = [
        "operator_id",
        "timestamp",
        "signature",
        "items",
        "all_or_none",
        "provider_id",
    ]

    def validate(self, attrs):
        self.missing_params_validator(attrs)
        self.validate_serializer_operator_id(attrs["operator_id"])
        self.signature_validator(
            operator_id=attrs["operator_id"],
            signature=attrs["signature"],
            timestamp=attrs["timestamp"],
        )
        return attrs


class WinItemSerializer(DataValidator, serializers.Serializer):
    player_id = serializers.CharField(required=False)
    game_id = serializers.IntegerField(required=False)
    round_id = serializers.CharField(required=False)
    tx_id = serializers.CharField(required=False)
    operation_type = serializers.IntegerField(required=False)
    bet_tx_id = serializers.CharField(required=False)
    bet_operation_type = serializers.IntegerField(required=False)
    currency_id = serializers.CharField(required=False)
    win_amount = serializers.IntegerField(required=False)
    bonus_ticket_id = serializers.CharField(required=False, allow_blank=True)
    rake = serializers.CharField(required=False)
    info = serializers.CharField(required=False)
    win_type = serializers.IntegerField(required=False)
    metadata = serializers.CharField(allow_blank=True)
    round_finished = serializers.BooleanField(required=False)
    package_id = serializers.IntegerField(required=False)

    required_attrs = [
        "player_id",
        "tx_id",
        "bet_operation_type",
        "operation_type",
        "currency_id",
        "win_amount",
        "info",
        "round_finished",
    ]

    def validate_serializer_operation_type(self, operation_type):
        if BET_OPERATION_TYPES.get(operation_type) is None:
            raise serializers.ValidationError(
                {"error_code": 19, "error_message": "Incorrect Operation Type"}
            )


class WinTransactionSerializer(DataValidator, serializers.Serializer):
    items = WinItemSerializer(many=True, required=False)
    all_or_none = serializers.BooleanField(required=False, default=False)
    provider_id = serializers.CharField(required=False, allow_blank=True)
    required_attrs = [
        "operator_id",
        "timestamp",
        "signature",
        "items",
        "all_or_none",
        "provider_id",
    ]

    def validate(self, attrs):
        self.missing_params_validator(attrs)
        self.validate_serializer_operator_id(attrs["operator_id"])
        self.signature_validator(
            operator_id=attrs["operator_id"],
            signature=attrs["signature"],
            timestamp=attrs["timestamp"],
        )
        return attrs


class RefundItemSerializer(DataValidator, serializers.Serializer):
    player_id = serializers.CharField(required=False)
    original_tx_id = serializers.CharField(required=False)
    round_id = serializers.CharField(required=False)
    refund_round = serializers.BooleanField(required=False)
    info = serializers.CharField(required=False)
    tx_id = serializers.CharField(required=False)
    metadata = serializers.CharField(required=False, allow_blank=True)

    required_items = ["tx_id", "refund_round", "info"]

    def validate(self, attrs):
        self.missing_params_validator(attrs)
        return super().validate(attrs)


class RefundTransactionSerializer(DataValidator, serializers.Serializer):
    items = RefundItemSerializer(many=True, required=False)
    all_or_none = serializers.BooleanField(required=False)
    provider_id = serializers.CharField(required=False, allow_blank=True)

    required_attrs = [
        "operator_id",
        "timestamp",
        "signature",
        "items",
        "all_or_none",
        "provider_id",
    ]

    def validate(self, attrs):
        self.missing_params_validator(attrs)
        return super().validate(attrs)
