"""
API viewset for handling deposit transactions.

This viewset is responsible for processing requests related to deposits.
It uses the DepositPayloadSerializer to validate the incoming data and
the deposit_url function to process the deposit request.

Actions:
    create_deposit (POST): Handle POST requests for deposit payloads.
"""

import logging
import traceback

import requests
from django.utils import timezone
from rest_framework import permissions as rest_permissions
from rest_framework import status
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from app.data.models import User
from app.data.models.stp import STPToken
from app.interfaces.api.serializers import galaxy as galaxy_serializers
from app.interfaces.api.serializers.galaxy.auth import authenticate
from app.interfaces.api.serializers.galaxy.balance import BalanceService
from app.interfaces.api.serializers.galaxy.bet import BetHandler
from app.interfaces.api.serializers.galaxy.refund import refund_transactions
from app.interfaces.api.serializers.galaxy.win import WinHandler

# Set up logging
logger = logging.getLogger(__name__)


class GalaxyViewSet(viewsets.GenericViewSet):
    @classmethod
    def error_response(cls):
        """
        Helper method to return a standard invalid token response
        """
        return Response(
            {
                "errorCode": "error_code",
                "message": "Tmessage",
            },
            status=status.HTTP_401_UNAUTHORIZED,
        )

    @action(
        detail=False,
        methods=["post"],
        permission_classes=[rest_permissions.IsAuthenticated],
        serializer_class=galaxy_serializers.AuthSerializer,
    )
    def authenticate(self, request):
        user_id = request.user.id
        user = User.objects.get(id=user_id)
        token = STPToken.objects.filter(user=user).first()
        if not token:
            token = STPToken.create_token_for_user(user_id)
        elif token.expiry < timezone.now():
            token.delete()
            token = STPToken.create_token_for_user(user_id)

        try:
            response_data, response_status = authenticate(
                request.data, galaxy_serializers.AuthSerializer, user, token.token
            )
            return Response(response_data, status=response_status)
        except requests.exceptions.RequestException as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(
        methods=["POST"],
        detail=False,
        permission_classes=[rest_permissions.IsAuthenticated],
        serializer_class=galaxy_serializers.GetBalanceSerializer,
    )
    def get_balance(self, request):
        """
        Handle POST requests to get player balance.
        Args:
            request (Request): The incoming HTTP request.
        Returns:
            Response: The HTTP response containing the response data and status.
        """
        user = request.user
        try:
            serializer = self.get_serializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            request_data = serializer.validated_data

            response_data, error_code, message = BalanceService.get_balance(
                request_data, galaxy_serializers.GetBalanceSerializer, user
            )

            if error_code != 1:
                return Response(
                    {"errorCode": error_code, "message": message},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            return Response(response_data, status=status.HTTP_200_OK)
        except ValidationError as e:
            return Response(
                {"errorCode": "VALIDATION_ERROR", "message": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            logger.exception(str(e))  # noqa: TRY401
            error_message = f"An unexpected error occurred: {e!s}\n{traceback.format_exc()}"
            return Response(
                {"errorCode": "INTERNAL_SERVER_ERROR", "message": error_message},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @action(
        detail=False,
        methods=["post"],
        permission_classes=[rest_permissions.IsAuthenticated],
        serializer_class=galaxy_serializers.BetTransactionSerializer,
    )
    def bet(self, request):
        # Check if the input is a single transaction or multiple transactions
        if isinstance(request.data, dict) and "transactions" not in request.data:
            # Single transaction
            serializer = galaxy_serializers.TransactionSerializer(data=request.data)
        else:
            # Multiple transactions
            serializer = galaxy_serializers.BetTransactionSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {"errorCode": "VALIDATION_ERROR", "message": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        validated_data = serializer.validated_data

        # If it's a single transaction, wrap it in a list for consistency
        if isinstance(serializer, galaxy_serializers.TransactionSerializer):
            validated_data = {"transactions": [validated_data]}

        bet_handler = BetHandler(
            validated_data, galaxy_serializers.BetTransactionSerializer, request.user
        )
        response, status_code = bet_handler.process()

        return Response(response, status=status_code)

    @action(
        detail=False,
        methods=["post"],
        permission_classes=[rest_permissions.IsAuthenticated],
        # Single transaction
        serializer_class=galaxy_serializers.WinTransactionSerializer,
    )
    def win(self, request):
        # Check if the input is a single transaction or multiple transactions
        if isinstance(request.data, dict) and "transactions" not in request.data:
            # Single transaction
            serializer = galaxy_serializers.WinItemSerializer(data=request.data)
        else:
            # Multiple transactions
            serializer = galaxy_serializers.WinTransactionSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {"errorCode": "VALIDATION_ERROR", "message": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        validated_data = serializer.validated_data

        # If it's a single transaction, wrap it in a list for consistency
        if isinstance(serializer, galaxy_serializers.WinItemSerializer):
            validated_data = {"transactions": [validated_data]}

        win_handler = WinHandler(
            validated_data, galaxy_serializers.WinTransactionSerializer, request.user
        )
        response, status_code = win_handler.process()

        return Response(response, status=status_code)

    @action(
        methods=["GET"],
        detail=False,
        permission_classes=[rest_permissions.IsAuthenticated],
        url_path="token",
    )
    def generate_token(self, request):
        """
        get the user id from the request and
        use it to generate a token then return it.
        If a token exists, return that token.
        """
        user_id = request.user.id
        user = User.objects.get(id=user_id)
        token = STPToken.objects.filter(user=user).first()
        if not token:
            # token for this user does not exist in the database, create a new one
            token = STPToken.create_token_for_user(user_id)
        elif token.expiry < timezone.now():
            token.delete()
            token = STPToken.create_token_for_user(user_id)

        return Response({"token": token.token}, status=status.HTTP_201_CREATED)

    @action(
        detail=False,
        methods=["post"],
        permission_classes=[rest_permissions.IsAuthenticated],
        serializer_class=galaxy_serializers.RefundTransactionSerializer,
    )
    def refund(self, request):
        user = request.user
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            request_data = serializer.validated_data
            refund_data, status_code = refund_transactions(
                request_data, galaxy_serializers.RefundTransactionSerializer, user
            )
            return Response(refund_data, status=status_code)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
