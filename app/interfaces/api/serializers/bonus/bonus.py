# serializers.py
from rest_framework import serializers


class BonusBalanceSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)
