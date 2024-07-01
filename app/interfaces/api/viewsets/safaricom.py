"""
API viewset for handling deposit transactions.

This viewset is responsible for processing requests related to deposits.
It uses the DepositPayloadSerializer to validate the incoming data and
the deposit_url function to process the deposit request.

Actions:
    create_deposit (POST): Handle POST requests for deposit payloads.
"""

import logging

import requests
from asgiref.sync import async_to_sync
from rest_framework import permissions as rest_permissions
from rest_framework import status
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from app.application.repository.transactions import TransactionRepository
from app.application.repository.users import UserRepository
from app.interfaces.api.serializers import safaricom as safaricom_serializers
from app.interfaces.api.serializers.safaricom.depo import deposits
from app.interfaces.api.serializers.safaricom.withdraw import withdrawer_url

# Set up logging
logger = logging.getLogger(__name__)


class SafaricomViewSet(viewsets.GenericViewSet):
    serializer_class = safaricom_serializers.WithdrawPaySerializer

    @action(detail=False, permission_classes=[rest_permissions.IsAuthenticated], methods=["post"])
    def depo(self, request):
        """
        Handle POST requests to send a payload for deposit.
        Args:
            request (Request): The incoming HTTP request.
        Returns:
            Response: The HTTP response containing the response data and status.
        """
        # Get the user object (replace this with your actual logic)
        user = request.user
        try:
            response_data, response_status = async_to_sync(deposits)(
                request.data, safaricom_serializers.WithdrawPaySerializer, user
            )
            return Response(response_data, status=response_status)
        except requests.exceptions.RequestException as e:
            # Log the error
            logger.exception(str(e))  # noqa: TRY401
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(
        detail=False,
        methods=["post"],
        permission_classes=[rest_permissions.IsAuthenticated],
        serializer_class=safaricom_serializers.WithdrawPaySerializer,
    )
    def withdrawer(self, request):
        """
        Handle POST requests to send a payload for withdrawal.
        The serializer_class is set in the @action decorator.

        Args:
        request (Request): The incoming HTTP request.

        Returns:
        Response: The HTTP response containing the response data and status.
        """
        try:
            user = request.user
            response_data, response_status = withdrawer_url(
                request.data, safaricom_serializers.WithdrawPaySerializer, user
            )
            return Response(response_data, status=response_status)
        except requests.exceptions.RequestException as e:
            # Log the error
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(
        detail=False,
        methods=["post"],
        serializer_class=safaricom_serializers.ConfirmPaymentSerializer,
        permission_classes=[rest_permissions.AllowAny],
    )
    def confirmation_url(self, request):
        """
        Process a transaction.
        Args:
        request (Request): The incoming HTTP request.
        Returns:
        Response: The HTTP response containing the result of the transaction.
        """
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            data = serializer.validated_data
            # Add '+' prefix to the phone number if it's not present
            cleaned_phone_number = data["phone_number"]
            if not cleaned_phone_number.startswith("+"):
                cleaned_phone_number = "+" + cleaned_phone_number

            # Retrieve user from the database where phone_number = cleaned_phone_number
            user = UserRepository.get_user_by_phone_number(cleaned_phone_number)

            if not user:
                msg = "User not found in the database"
                raise ValueError(msg)

            # Check if the cleaned phone number matches the user's phone number in the database
            if cleaned_phone_number != user.phone_number:
                msg = "Phone number mismatch"
                raise ValueError(msg)

            transaction_obj, new_balance, updated_at = TransactionRepository.transaction_credit(
                data, user
            )

            logger.info("Transaction processed: %s", transaction_obj)

            return Response(
                {
                    "ResultCode": 0,
                    "ResultDesc": "Transaction processed successfully",
                    "TransactionID": transaction_obj.transaction_id,
                    "NewBalance": new_balance,
                    "UpdatedAt": updated_at,
                },
                status=status.HTTP_200_OK,
            )
        except ValueError as exc:
            logger.exception("Error processing transaction: %s", exc)  # noqa: TRY401
            return Response(
                {"ResultCode": 1, "ResultDesc": f"Error processing transaction: {exc}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @action(
        detail=False,
        methods=["post"],
        serializer_class=safaricom_serializers.ConfirmPaymentSerializer,
        permission_classes=[rest_permissions.AllowAny],
    )
    def withdraw_confirmation_url(self, request):
        """
        Process a transaction.
        Args:
        request (Request): The incoming HTTP request.
        Returns:
        Response: The HTTP response containing the result of the transaction.
        """
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            data = serializer.validated_data
            # Add '+' prefix to the phone number if it's not present
            cleaned_phone_number = data["phone_number"]
            if not cleaned_phone_number.startswith("+"):
                cleaned_phone_number = "+" + cleaned_phone_number
                logger.info("Cleaned phone number: %s", cleaned_phone_number)   

            # Retrieve user from the database where phone_number = cleaned_phone_number
            user = UserRepository.get_user_by_phone_number(cleaned_phone_number)
            logger.info("User: %s", user)

            if not user:
                msg = "User not found in the database"
                raise ValueError(msg)

            # Check if the cleaned phone number matches the user's phone number in the database
            if cleaned_phone_number != user.phone_number:
                msg = "Phone number mismatch"
                raise ValueError(msg)
            # Process the transaction using TransactionRepository
            transaction_obj, new_balance, updated_at = TransactionRepository.transaction_debit(
                data, user
            )

            logger.info("Transaction processed: %s", transaction_obj)

            return Response(
                {
                    "ResultCode": 0,
                    "ResultDesc": "Transaction processed successfully",
                    "TransactionID": transaction_obj.transaction_id,
                    "NewBalance": new_balance,
                    "UpdatedAt": updated_at,
                },
                status=status.HTTP_200_OK,
            )
        except ValueError as exc:
            logger.exception("Error processing transaction: %s", exc)  # noqa: TRY401
            return Response(
                {"ResultCode": 1, "ResultDesc": f"Error processing transaction: {exc}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
