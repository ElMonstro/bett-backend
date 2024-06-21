from rest_framework import serializers


class AuthSerializer(serializers.Serializer):
    operator_id = serializers.CharField(required=True)
    secret_key = serializers.CharField(required=True)

    def create(self, validated_data):
        # Implement the create method logic here
        pass

    def update(self, instance, validated_data):
        # Implement the update method logic here
        pass


class GetBalanceSerializer(serializers.Serializer):
    operator_id = serializers.CharField()
    secret_key = serializers.CharField()
    token = serializers.CharField()
    playerId = serializers.CharField()  # noqa: N815
    currencyId = serializers.CharField()  # noqa: N815

    def create(self, validated_data):
        # Implement the create method logic here
        pass

    def update(self, instance, validated_data):
        # Implement the update method logic here
        pass


class TransactionSerializer(serializers.Serializer):
    token = serializers.CharField(required=True)
    playerId = serializers.CharField(required=True)  # noqa: N815
    gameId = serializers.IntegerField(required=True)  # noqa: N815
    roundId = serializers.CharField(required=True)  # noqa: N815
    txId = serializers.CharField(required=True)  # noqa: N815
    operationType = serializers.IntegerField(required=True)  # noqa: N815
    currencyId = serializers.CharField(required=True)  # noqa: N815
    betAmount = serializers.DecimalField(max_digits=10, decimal_places=2, required=True)  # noqa: N815
    changeBalance = serializers.BooleanField(required=True)  # noqa: N815
    ignoreExpiry = serializers.BooleanField(required=False, default=False)  # noqa: N815
    bonusTicketId = serializers.CharField(required=False, allow_blank=True)  # noqa: N815
    info = serializers.CharField(required=False, allow_blank=True)
    metadata = serializers.CharField(required=False, allow_blank=True)
    IsCombineRounds = serializers.BooleanField(required=False, default=False)

    def create(self, validated_data):
        # Implement the create method logic here
        pass

    def update(self, instance, validated_data):
        # Implement the update method logic here
        pass


class BetTransactionSerializer(serializers.Serializer):
    transactions = TransactionSerializer(many=True, required=False)
    allOrNone = serializers.BooleanField(required=False, default=False)  # noqa: N815
    providerId = serializers.CharField(required=False, allow_blank=True)  # noqa: N815

    def validate(self, data):  # Rename 'attrs' to 'data'
        if not data.get("transactions"):
            msg = "At least one transaction is required."
            raise serializers.ValidationError(msg)
        return data

    def create(self, validated_data):
        # Implement the create method logic here
        pass

    def update(self, instance, validated_data):
        # Implement the update method logic here
        pass


class WinItemSerializer(serializers.Serializer):
    gameId = serializers.IntegerField()  # noqa: N815
    roundId = serializers.CharField()  # noqa: N815
    txId = serializers.CharField()  # noqa: N815
    operationType = serializers.IntegerField()  # noqa: N815
    betOperationType = serializers.IntegerField()  # noqa: N815
    currencyId = serializers.CharField()  # noqa: N815
    winAmount = serializers.IntegerField()  # noqa: N815
    bonusTicketId = serializers.CharField(allow_blank=True)  # noqa: N815
    rake = serializers.DecimalField(max_digits=10, decimal_places=2, allow_null=True)
    info = serializers.CharField()
    metadata = serializers.CharField(allow_blank=True)


class WinTransactionSerializer(serializers.Serializer):
    transactions = WinItemSerializer(many=True, required=False)
    allOrNone = serializers.BooleanField(required=False, default=False)  # noqa: N815
    providerId = serializers.CharField(required=False, allow_blank=True)  # noqa: N815


class RefundItemSerializer(serializers.Serializer):
    playerId = serializers.PrimaryKeyRelatedField(read_only=True)  # noqa: N815
    originalTxId = serializers.CharField(max_length=255)  # noqa: N815
    roundId = serializers.CharField(max_length=255)  # noqa: N815
    refundRound = serializers.CharField(max_length=255)  # noqa: N815
    info = serializers.CharField()
    txId = serializers.CharField()  # noqa: N815
    metadata = serializers.CharField(allow_blank=True)


class RefundTransactionSerializer(serializers.Serializer):
    refund_transactions = RefundItemSerializer(many=True, required=False)
    allOrNone = serializers.BooleanField(required=False, default=False)  # noqa: N815
    providerId = serializers.CharField(required=False, allow_blank=True)  # noqa: N815
