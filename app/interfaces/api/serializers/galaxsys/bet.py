from rest_framework import serializers
from app.data.choices.gal import BET_OPERATION_TYPES
from app.interfaces.api.serializers.galaxsys.serializer import DataValidator, CustomGalaxsysException


class BetItemSerializer(DataValidator, serializers.Serializer):
    player_id = serializers.CharField(required=False)
    token = serializers.CharField(required=False)
    game_id = serializers.IntegerField(required=False)
    round_id = serializers.CharField(required=False, allow_null=True)
    tx_id = serializers.CharField(required=False)
    operation_type = serializers.IntegerField(required=False)
    currency_id = serializers.CharField(required=False)
    bet_amount = serializers.DecimalField(max_digits=20, decimal_places=6, required=False)
    change_balance = serializers.BooleanField(required=False)
    ignore_expiry = serializers.BooleanField(required=False, default=False)
    bonus_ticket_id = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    info = serializers.CharField(required=False, allow_blank=True)
    metadata = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    is_combine_rounds = serializers.BooleanField(required=False, default=False, allow_null=True)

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
            raise CustomGalaxsysException(
                detail="Incorrect Operation Type", error_code=19
            )

    def validate_player_from_token(self, token, player_id):
        if self.context["token_users"].get(token):
            if str(self.context["token_users"][token].id) != player_id:
                raise CustomGalaxsysException(
                    detail="Wrong Player Id", error_code=4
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
