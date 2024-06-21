from iso4217 import Currency
from rest_framework import serializers


class STPStakeSerializer(serializers.Serializer):
    amount = serializers.IntegerField(required=True)
    currency = serializers.CharField(required=True)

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


class StpConversionSerializer(serializers.Serializer):
    value = serializers.IntegerField(required=True)
    currency = serializers.CharField(required=True)


class STPFreeRoundConditionSerializer(serializers.Serializer):
    campaign = serializers.CharField(required=True)
    conversion = StpConversionSerializer()


class STPDebitTransactionSerializer(serializers.Serializer):
    transaction_id = serializers.CharField(required=True)
    game_id = serializers.CharField(required=True)
    game_kind = serializers.CharField(required=True)
    game_variant = serializers.CharField(required=True)
    game_play_id = serializers.CharField(required=True)
    stake = STPStakeSerializer()
    is_free_round = serializers.BooleanField(required=False, allow_null=True)
    free_round_condition = STPFreeRoundConditionSerializer(required=False, allow_null=True)

    def to_internal_value(self, data):
        data["transaction_id"] = data.pop("transactionId", None)
        data["game_id"] = data.pop("gameId", None)
        data["game_kind"] = data.pop("gameKind", None)
        data["game_variant"] = data.pop("gameVariant", None)
        data["game_play_id"] = data.pop("gamePlayId", None)
        data["is_free_round"] = data.pop("isFreeRound", None)
        data["free_round_condition"] = data.pop("freeRoundCondition", None)
        return super().to_internal_value(data)
