from drf_spectacular.utils import OpenApiExample
from rest_framework import status

SESSION_NOT_FOUND = OpenApiExample(
    "Session Not Found Example",
    value={"error_code": 2, "error_message": "Wrong token", "example": {"detail": "Wrong token"}},
    response_only=True,
    status_codes=str(status.HTTP_400_BAD_REQUEST),
)

SESSION_EXPIRED = OpenApiExample(
    "Session Expired Example",
    value={
        "error_code": 3,
        "error_message": "The token has expired",
        "example": {"detail": "The token has expired"},
    },
    response_only=True,
    status_codes=str(status.HTTP_400_BAD_REQUEST),
)

WRONG_API_CREDENTIALS = OpenApiExample(
    "Wrong API Credentials Example",
    value={
        "error_code": 12,
        "error_message": "Wrong signature",
        "example": {"detail": "Wrong signature"},
    },
    response_only=True,
    status_codes=str(status.HTTP_400_BAD_REQUEST),
)

WRONG_OPERATOR_ID = OpenApiExample(
    "Wrong Operator ID Example",
    value={
        "error_code": 15,
        "error_message": "The operatorid does not match the session Operator ID",
        "example": {"detail": "The operatorid does not match the session Operator ID"},
    },
    response_only=True,
    status_codes=str(status.HTTP_400_BAD_REQUEST),
)

REQUEST_PARAM_MISSING = OpenApiExample(
    "Request Parameter Missing Example",
    value={
        "error_code": 17,
        "error_message": "Non-optional parameter(s) is missing",
        "example": {"detail": "Non-optional parameter(s) is missing"},
    },
    response_only=True,
    status_codes=str(status.HTTP_400_BAD_REQUEST),
)

INVALID_DATA = OpenApiExample(
    "Invalid Data Example",
    value={
        "error_code": 18,
        "error_message": "Garbled or incorrect data",
        "example": {"detail": "Garbled or incorrect data"},
    },
    response_only=True,
    status_codes=str(status.HTTP_400_BAD_REQUEST),
)

PLAYER_VERIFICATION_FAILED = OpenApiExample(
    "Player Verification Failed Example",
    value={
        "error_code": 23,
        "error_message": "The player does not pass verification",
        "example": {"detail": "The player does not pass verification"},
    },
    response_only=True,
    status_codes=str(status.HTTP_400_BAD_REQUEST),
)

GAME_NOT_AVAILABLE = OpenApiExample(
    "Game Not Available Example",
    value={
        "error_code": 26,
        "error_message": "The game is not available",
        "example": {"detail": "The game is not available"},
    },
    response_only=True,
    status_codes=str(status.HTTP_400_BAD_REQUEST),
)

GENERAL_ERROR = OpenApiExample(
    "General Error Example",
    value={
        "error_code": 999,
        "error_message": "Other errors",
        "example": {"detail": "Other errors"},
    },
    response_only=True,
    status_codes=str(status.HTTP_400_BAD_REQUEST),
)

# Example usage:
