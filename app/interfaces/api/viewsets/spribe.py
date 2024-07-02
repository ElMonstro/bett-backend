from http import HTTPMethod

from django.utils.functional import cached_property
from drf_spectacular.utils import extend_schema
from rest_framework import decorators
from rest_framework import permissions as rest_permissions
from rest_framework import status
from rest_framework import viewsets
from rest_framework.response import Response

from app.application.utils import tokens
from app.application.utils.loggers import AppLogger
from app.interfaces.api.serializers import spribe as spribe_serializers
from app.interfaces.api.serializers.spribe import examples as spribe_examples
from app.interfaces.api.serializers.spribe import inline_serializers as spribe_inline_serializers

API_RESPONSE = spribe_serializers.Response

LOGGER = AppLogger(__name__)


class Spribe(viewsets.GenericViewSet):
    """Spribe Methods."""

    permission_classes = [rest_permissions.AllowAny]
    http_method_names = ["post"]
    serializer_class = spribe_serializers.Auth
    headers = {
        "content_type": "application/json;charset=UTF-8",
    }

    @property
    def token_class(self):
        """Get the GameToken class to use for validating the token.

        Returns:
            Token: GameToken class
        """
        return tokens.GameToken

    @cached_property
    def get_request_user(self):
        """Get the user who made the request.

        Returns:
            data.User: User instance
        """
        return self.request.user

    @extend_schema(
        responses=spribe_inline_serializers.token_ok,
        examples=[
            spribe_examples.token_ok_response,
        ],
    )
    @decorators.action(
        detail=False,
        methods=[HTTPMethod.POST],
        serializer_class=None,
        permission_classes=[rest_permissions.IsAuthenticated],
    )
    def token(self, request):
        """Generate a new token for user.

        Returns:
            Response: Response with data and status code.
        """
        token = self.token_class.for_user(self.get_request_user)
        data = {
            "token": str(token),
            "user_id": str(self.get_request_user.id),
        }
        return Response(
            data=data, status=status.HTTP_200_OK, content_type="application/json;charset=utf-8"
        )

    @extend_schema(
        responses={
            status.HTTP_200_OK: API_RESPONSE,
            status.HTTP_401_UNAUTHORIZED: API_RESPONSE,
            status.HTTP_500_INTERNAL_SERVER_ERROR: API_RESPONSE,
        },
        examples=[
            spribe_examples.auth_ok_response,
            spribe_examples.auth_unauthorized_response,
            spribe_examples.auth_server_error_response,
        ],
    )
    @decorators.action(
        detail=False,
        methods=[HTTPMethod.POST],
        serializer_class=spribe_serializers.Auth,
    )
    def auth(self, request):
        """Authenticate user request from spribe.

        Returns:
            Response: Response with data and status code.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.process()
        response_data, response_code = serializer.response_data
        return Response(
            response_data, status=response_code, content_type="application/json;charset=utf-8"
        )

    @extend_schema(
        responses={
            status.HTTP_200_OK: API_RESPONSE,
            status.HTTP_401_UNAUTHORIZED: API_RESPONSE,
            status.HTTP_500_INTERNAL_SERVER_ERROR: API_RESPONSE,
        },
        examples=[
            spribe_examples.auth_ok_response,
            spribe_examples.auth_unauthorized_response,
            spribe_examples.auth_server_error_response,
        ],
    )
    @decorators.action(
        detail=False,
        methods=[HTTPMethod.POST],
        serializer_class=spribe_serializers.Info,
    )
    def info(self, request, pk=None):
        """Get the user's info."""
        return self.auth(request)

    @decorators.action(
        detail=False,
        methods=[HTTPMethod.POST],
        serializer_class=spribe_serializers.Withdraw,
    )
    def withdraw(self, request, pk=None):
        """Handle withdrawals."""
        msg = f"Withdrawal request received: {request.data}"
        LOGGER.info(msg)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.process()
        response_data = serializer.response_data

        msg = f"Withdrawal request processed: {response_data}"
        LOGGER.info(msg)
        return Response(
            response_data,
            status=response_data.get("code"),
            content_type="application/json;charset=utf-8",
        )

    @decorators.action(
        detail=False,
        methods=[HTTPMethod.POST],
        serializer_class=spribe_serializers.Deposit,
    )
    def deposit(self, request):
        """Handle deposits."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.process()
        response_data = serializer.response_data
        response_code = serializer.response_data.get("code")
        return Response(
            response_data,
            status=response_code,
            content_type="application/json;charset=utf-8"
        )

    @decorators.action(
        detail=False,
        methods=[HTTPMethod.POST],
        serializer_class=spribe_serializers.RollBack,
    )
    def rollback(self, request):
        """Handle transaction rollbacks."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.process()
        response_data = serializer.response_data.get("data")
        response_code = serializer.response_data.get("code")
        return Response(
            response_data,
            status=response_code,
            content_type="application/json;charset=utf-8"
        )

    @decorators.action(
        detail=False,
        methods=[HTTPMethod.POST],
        serializer_class=spribe_serializers.PlayerNotification,
    )
    def playerNotificationCallback(self, request):  # noqa: N802
        """Handle player notifications actions."""
        return Response({"WIP"}, status=status.HTTP_200_OK)
