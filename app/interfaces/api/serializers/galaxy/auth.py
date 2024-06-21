from datetime import UTC
from datetime import datetime

from rest_framework import serializers
from rest_framework import status

from .signatures import ToKenSignature


def authenticate(request_data, serializer_class, user, token):
    try:
        serializer = serializer_class(data=request_data)
        serializer.is_valid(raise_exception=True)
        validated_data = serializer.validated_data

        operator_id = validated_data["operator_id"]
        secret_key = validated_data["secret_key"]
        timestamp = datetime.now(UTC).isoformat()

        token_signature = ToKenSignature()
        message = f"{timestamp}{operator_id}"
        signature = token_signature.generate_signature(message, secret_key)

        response_data = {
            "operatorId": operator_id,
            "timestamp": timestamp,
            "signature": signature,
            "token": token,
            "errorCode": 1,
            "playerId": user.id,
        }
        return response_data, status.HTTP_200_OK  # noqa: TRY300
    except serializers.ValidationError as e:
        return e.detail, status.HTTP_400_BAD_REQUEST
