from iso4217 import Currency
from rest_framework import serializers

from app.interfaces.api.serializers.stp.debit import STPFreeRoundConditionSerializer


class STPPayoutSerializer(serializers.Serializer):
    amount = serializers.IntegerField()
    currency = serializers.CharField()

    def validate_amount(self, amount):
        if amount < 0:
            msg = "stake amount cannot be negative"
            raise serializers.ValidationError(msg)
        return amount

    def validate_currency(self, currency):
        if currency.lower() not in Currency.__members__ or currency.lower() == "xxx":
            msg = "Invalid Currency Code"
            raise serializers.ValidationError(msg)

        return currency


class STPCreditTransactionSerializer(serializers.Serializer):
    transaction_id = serializers.CharField(required=True)
    game_id = serializers.CharField(required=True)
    game_kind = serializers.CharField(required=True)
    game_variant = serializers.CharField(required=True)
    game_play_id = serializers.CharField(required=True)
    payout = STPPayoutSerializer()
    payout_factor = serializers.DecimalField(max_digits=10, decimal_places=3, required=True)
    is_free_round = serializers.BooleanField(required=False, allow_null=True)
    free_round_condition = STPFreeRoundConditionSerializer(required=False, allow_null=True)

    def to_internal_value(self, data):
        data["transaction_id"] = data.pop("transactionId", None)
        data["game_id"] = data.pop("gameId", None)
        data["game_kind"] = data.pop("gameKind", None)
        data["game_variant"] = data.pop("gameVariant", None)
        data["game_play_id"] = data.pop("gamePlayId", None)
        data["payout_factor"] = data.pop("payoutFactor", None)
        data["is_free_round"] = data.pop("isFreeRound", None)
        data["free_round_condition"] = data.pop("freeRoundCondition", None)
        data["payout_factor"] = 1.00

        return super().to_internal_value(data)
