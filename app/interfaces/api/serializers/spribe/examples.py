import uuid

from drf_spectacular.utils import OpenApiExample
from rest_framework import status

auth_ok_response = OpenApiExample(
    "Auth Success Example",
    value={
        "code": status.HTTP_200_OK,
        "message": "Ok",
        "data": {
            "user_id": str(uuid.uuid4()),
            "username": "+251******",
            "balance": 500,
            "currency": "ETB",
        },
    },
    response_only=True,
    status_codes=[str(status.HTTP_200_OK)],
)

auth_unauthorized_response = OpenApiExample(
    "Auth Unauthorized Example",
    value={
        "code": status.HTTP_401_UNAUTHORIZED,
        "message": "User token is invalid or expired",
    },
    response_only=True,
    status_codes=[str(status.HTTP_401_UNAUTHORIZED)],
)

auth_server_error_response = OpenApiExample(
    "Auth Server Error Example",
    value={
        "code": status.HTTP_500_INTERNAL_SERVER_ERROR,
        "message": "User token is invalid or expired",
    },
    response_only=True,
    status_codes=[str(status.HTTP_500_INTERNAL_SERVER_ERROR)],
)

token_ok_response = OpenApiExample(
    "Token Success Example",
    value={
        "user_id": str(uuid.uuid4()),
        "token": "sww4e15f5r65sf561v67tyutg7tv7t76t76t",
    },
    response_only=True,
    status_codes=[str(status.HTTP_200_OK)],
)
