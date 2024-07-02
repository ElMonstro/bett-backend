from django.utils.translation import gettext_lazy as _
from rest_framework import exceptions as rest_exceptions
from rest_framework import status


class InternalServerError(rest_exceptions.APIException):
    """Custom exception to handle 500 server errors."""

    status_code = status.HTTP_200_OK
    default_detail = {
        "message": _("Something went wrong while processing the request."),
        "code": status.HTTP_500_INTERNAL_SERVER_ERROR,
    }
    default_code = status_code


class AuthenticationFailed(rest_exceptions.ValidationError):
    status_code = status.HTTP_200_OK
    default_detail = {
        "message": _("Incorrect authentication credentials."),
        "code": status.HTTP_401_UNAUTHORIZED,
    }
    default_code = status_code


class InsufficentFundsError(rest_exceptions.APIException):
    status_code = status.HTTP_200_OK
    default_detail = {
        "message": _("Insufficient funds in player's account."),
        "code": status.HTTP_402_PAYMENT_REQUIRED,
    }
    default_code = status_code


class DuplicateTransactionError(rest_exceptions.APIException):
    status_code = status.HTTP_200_OK
    default_detail = {
        "message": _("Duplicate transaction."),
        "code": status.HTTP_409_CONFLICT,
    }
    default_code = status_code


class InvalidRollbackTransactionError(rest_exceptions.APIException):
    status_code = status.HTTP_200_OK
    default_detail = {
        "message": _("Transaction not found."),
        "code": status.HTTP_408_REQUEST_TIMEOUT,
    }
    default_code = status_code
