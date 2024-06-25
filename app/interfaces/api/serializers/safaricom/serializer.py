"""
This module contains serializers for handling withdrawal requests in a Django REST Framework
application.

It defines the `WithdrawSerializer` class, which is responsible for validating and deserializing
data related to withdrawal transactions. This includes fields such as the withdrawal amount,
phone number, description, and payment method.
"""

from rest_framework import serializers


class WithdrawPaySerializer(serializers.Serializer):
    """
    Serializer class for handling withdrawal requests.

    This serializer is used to validate and deserialize the data sent in withdrawal
    requests. It defines the fields required for a withdrawal transaction.
    """

    amount = serializers.CharField()
    phone_number = serializers.CharField()



class ConfirmPaymentSerializer(serializers.Serializer):
    """
    Serializer class for handling payment confirmation requests.

    This serializer is used to validate and deserialize the data sent in payment
    confirmation requests. It defines the fields required for a payment confirmation
    transaction.
    """

    amount = serializers.CharField()
    phone_number = serializers.CharField()
    transaction_id = serializers.CharField()
    mpesa_receipt = serializers.CharField()
    transaction_date = serializers.CharField()
    result_code = serializers.CharField()
    timestamp = serializers.CharField()


    class Meta:
        field_aliases = {
            "phoneNumber": "phone_number",
            "transactionId": "transaction_id",
            "mpesaReceipt": "mpesa_receipt",
            "transactionDate": "transaction_date",
            "resultCode": "result_code",
        }
    def __str__(self):
        return f"Transaction {self.transaction_id}"
