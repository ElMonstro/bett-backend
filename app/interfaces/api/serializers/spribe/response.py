from rest_framework import serializers

from app.data.choices.currencies import Currencies


class ResponseData(serializers.Serializer):
    """Spribe Auth Response Data

    Args:
        user_id (str): User identity
        username (str): Name of player
        balance (Decimal): Current balance of player in specified currency.
        currency (str): Currency of player
    """

    user_id = serializers.CharField()
    username = serializers.CharField()
    currency = serializers.ChoiceField(choices=Currencies.choices)
    balance = serializers.IntegerField(required=False)


class Response(serializers.Serializer):
    """Spribe Auth Response

    Attrs:
        code (str): HTTP code
        message (str): HTTP code message
        data (Serializer, optional): User data
    """

    code = serializers.IntegerField(read_only=True)
    message = serializers.CharField(read_only=True)
    data = ResponseData(
        allow_null=True,
        read_only=True,
    )
