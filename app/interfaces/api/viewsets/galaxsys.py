"""
API viewset for handling deposit transactions.

This viewset is responsible for processing requests related to deposits.
It uses the DepositPayloadSerializer to validate the incoming data and
the deposit_url function to process the deposit request.

Actions:
    create_deposit (POST): Handle POST requests for deposit payloads.
"""

import logging
from decimal import Decimal

from django.utils import timezone
from rest_framework import permissions as rest_permissions
from rest_framework import status
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from app.application.repository import UserRepository
from app.application.repository import WalletRepository
from app.application.repository.galaxsys.galaxsys_items_repository import GalaxsysItemsRepository
from app.application.utils.tokens import GameToken
from app.interfaces.api.serializers import galaxsys as galaxsys_serializers
from app.interfaces.api.serializers.galaxsys.bet import BetTransactionSerializer
from app.interfaces.api.serializers.galaxsys.refresh_token import RefreshTokenSerializer
from app.interfaces.api.serializers.galaxsys.serializer import CustomGalaxsysException
from app.interfaces.api.serializers.galaxsys.signatures import Signature

logger = logging.getLogger(__name__)


class GalaxyViewSet(viewsets.GenericViewSet):

    @classmethod
    def validate_signature(cls, operator_id, timestamp, signature):
        """
        Validate the signature of the request
        """
        generated_signature = Signature.generate_signature(operator_id, timestamp)
        if generated_signature != signature:
            return False
        return True

    @classmethod
    def error_response(cls):
        """
        Helper method to return a standard invalid token response
        """
        timestamp = timezone.now().strftime("%Y%m%d%H%M%S%f")
        signature = Signature.generate_signature(operator_id=None, timestamp=timestamp)
        return (Response(
            {
                "timestamp": timestamp,
                "signature": signature,
                "errorCode": 999
            },
            status=status.HTTP_200_OK,
        ))

    @classmethod
    def customizable_error_response(cls, error_code, detail):
        """
        Helper method to return a standard invalid token response
        """
        timestamp = timezone.now().strftime("%Y%m%d%H%M%S%f")
        signature = Signature.generate_signature(operator_id=None, timestamp=timestamp)
        return Response(
            {
                "timestamp": timestamp,
                "signature": signature,
                "errorCode": error_code,
                "detail": detail
            },
            status=status.HTTP_200_OK,
        )

    @classmethod
    def standard_response(cls, response_data, status_code):
        """
        Helper method to return a standard response
        """
        return Response(response_data, status=status_code)

    @action(
        detail=False,
        methods=["post"],
        permission_classes=[rest_permissions.AllowAny],
        serializer_class=galaxsys_serializers.AuthSerializer,
    )
    def authenticate(self, request):
        """
        Gets player and game details and sends them to galaxsys
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # compare the generated signature with the signature in the request
        token = serializer.validated_data["token"]
        token = GameToken(token, verify=False)
        user_id = token.get("user_id")
        user = UserRepository.get_user_by_id(user_id)
        balance, updated_at = WalletRepository.get_wallet_info(user)
        timestamp = timezone.now().strftime("%Y%m%d%H%M%S%f")
        signature = Signature.generate_signature(operator_id=None, timestamp=timestamp)
        response = {
            "timestamp": timestamp,
            "errorCode": 1,
            "message": "Success",
            "playerId": user_id,
            "userName": user.username,
            "balance": balance.quantize(Decimal("0.0001")),
            "birtDate": "1991-03-09 00:00:00.000",
            "email": "email@email.com",
            "gender": 1,
            "currencyId": "KES",
            "isReal": False,
            "firstName": "Joe",
            "lastName": "Gibbs",
            "signature": signature,
        }
        sent_response = GalaxyViewSet.standard_response(response, status.HTTP_200_OK)
        return sent_response

    @action(
        methods=["POST"],
        detail=False,
        permission_classes=[rest_permissions.AllowAny],
        serializer_class=galaxsys_serializers.GetBalanceSerializer,

        url_path="getbalance",
    )
    def get_balance(self, request):

        """
        Handle POST requests to get player balance.
        Args:
            request (Request): The incoming HTTP request.
        Returns:
            Response: The HTTP response containing the response data and status.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token = serializer.validated_data["token"]
        token = GameToken(token, verify=False)
        user_id = token.get("user_id")
        user = UserRepository.get_user_by_id(user_id)
        if str(user_id) != request.data["player_id"]:
            return GalaxyViewSet.customizable_error_response(
                error_code=4, detail="Wrong Player Id"
            )
        if not serializer.currency_validator(request.data["currency_id"], user.currency):
            GalaxyViewSet.customizable_error_response(
                error_code=16, detail="Wrong Currency Id"
            )

        balance, updated_at = WalletRepository.get_wallet_info(user)
        timestamp = timezone.now().strftime("%Y%m%d%H%M%S%f")
        signature = Signature.generate_signature(operator_id=None, timestamp=timestamp)
        return GalaxyViewSet.standard_response(
            {
                "timestamp": timestamp,
                "signature": signature,
                "errorCode": 1,
                "balance": float(f"{balance.quantize(Decimal("0.0001")):.4f}"),
                "currencyId": user.currency,
            },
            status_code=status.HTTP_200_OK,
        )

    @action(
        detail=False,
        methods=["post"],
        permission_classes=[rest_permissions.AllowAny],
        serializer_class=BetTransactionSerializer,
    )
    def bet(self, request):
        """
        Handle POST requests for bet transactions.

        """
        msg = f"received gal bet request: {request.data}"
        logger.info(msg)
        serializer = self.get_serializer(data=request.data, context={})
        serializer.is_valid(raise_exception=True)

        all_or_none = serializer.validated_data.get("all_or_none")
        response = []
        extras = {}
        if all_or_none:
            """
             all or none is true:
                if one of the items is duplicate, the remaining
                transactions of the array are processed,
                save all the transactions including the duplicates
                and return them in the response.
                If one of the transactions fails, all the transactions
                fail, return a response with timestamp, signature
                error code and items = NULL
            """
            try:
                GalaxsysItemsRepository.create_all_or_none_items(
                    response=response, items=serializer.validated_data["items"], extras=extras
                )

            except Exception as e:
                logging.exception(e)
            if response and response[0] == "NULL":
                response = None

        else:
            """
            all or none is false:
                if one of the items is duplicate, process all the others and fetch
                the the duplicate but with error 8
            """
            try:
                GalaxsysItemsRepository.create_bet_items(
                    response=response, items=serializer.validated_data["items"], extras=extras
                )
            except Exception as e:
                logger.exception(e)

        timestamp = timezone.now().strftime("%Y%m%d%H%M%S%f")
        signature = Signature.generate_signature(operator_id=None, timestamp=timestamp)
        return GalaxyViewSet.standard_response(
            response_data={
                "timestamp": timestamp,
                "signature": signature,
                "errorCode": 1,
                "items": response,
            },
            status_code=status.HTTP_200_OK,
        )

    @action(
        detail=False,
        methods=["post"],
        permission_classes=[rest_permissions.AllowAny],
        serializer_class=RefreshTokenSerializer,
        url_path="refreshtoken"
    )
    def refresh_token(self, request):
        """
        Handle POST requests to refresh a token.
        """
        serializer = self.get_serializer(data=request.data, context={})
        serializer.is_valid(raise_exception=True)
        token = serializer.process(serializer.validated_data)
        timestamp = timezone.now().strftime("%Y%m%d%H%M%S%f")
        signature = Signature.generate_signature(operator_id=None, timestamp=timestamp)

        return GalaxyViewSet.standard_response(
            response_data={
                "timestamp": timestamp,
                "signature": signature,
                "errorCode": 1,
                "token": str(token)
            },
            status_code=status.HTTP_200_OK,
        )

    @action(
        detail=False,
        methods=["post"],
        permission_classes=[rest_permissions.AllowAny],
        serializer_class=galaxsys_serializers.WinTransactionSerializer,
    )
    def win(self, request):
        msg = f"received gal win request: {request.data}"
        logger.info(msg)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        all_or_none = serializer.validated_data.get("all_or_none")
        response = []
        if all_or_none:
            """
             all or none is true:
                if one of the items is duplicate, the remaining
                transactions of the array are processed,
                save all the transactions including the duplicates
                and return them in the response.
                If one of the transactions fails, all the transactions
                fail, return a response with timestamp, signature
                error code and items = NULL
            """
            try:
                GalaxsysItemsRepository.create_all_or_none_win_items(
                    response=response, items=serializer.validated_data["items"]
                )
            except Exception as e:
                logger.exception(e)
            if response and response[0] == "NULL":
                response = "NULL"
        else:
            """
            all or none is false:
                if one of the items is duplicate, process all the others and fetch
                the the duplicate but with error 8
            """
            try:
                GalaxsysItemsRepository.create_win_items(
                    response=response, items=serializer.validated_data["items"]
                )
            except Exception as e:
                logger.exception(e)

        timestamp = timezone.now().strftime("%Y%m%d%H%M%S%f")
        signature = Signature.generate_signature(operator_id=None, timestamp=timestamp)
        return GalaxyViewSet.standard_response(
            response_data={
                "timestamp": timestamp,
                "signature": signature,
                "errorCode": 1,
                "items": response,
            },
            status_code=status.HTTP_200_OK,
        )

    @action(
        methods=["POST"],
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
        token = GameToken.for_user(request.user)
        return Response({"token": str(token)}, status=status.HTTP_201_CREATED)

    @action(
        detail=False,
        permission_classes=[rest_permissions.AllowAny],
    )
    def ping(self, request):
        return Response(
            {
                "message": "pong",
            },
            status=status.HTTP_200_OK,
        )

    @action(
        detail=False,
        methods=["post"],
        permission_classes=[rest_permissions.AllowAny],
        serializer_class=galaxsys_serializers.RefundTransactionSerializer,
    )
    def refund(self, request):
        msg = f"received refund request: {request.data}"
        logger.info(msg)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        response = []

        all_or_none = serializer.validated_data.get("all_or_none")
        if all_or_none:
            """
            """
            try:
                GalaxsysItemsRepository.refund_all_or_none_items(
                    response, serializer.validated_data["items"]
                )
            except Exception as e:
                logger.exception(e)
        else:
            try:
                GalaxsysItemsRepository.refund_items(response, serializer.validated_data["items"])
            except Exception as e:
                print(f"***** exception refunding {e}")
                logger.exception(e)
        timestamp = timezone.now().strftime("%Y%m%d%H%M%S%f")
        signature = Signature.generate_signature(operator_id=None, timestamp=timestamp)

        return GalaxyViewSet.standard_response(
            response_data={
                "timestamp": timestamp,
                "signature": signature,
                "errorCode": 1,
                "items": response,
            },
            status_code=status.HTTP_200_OK,
        )
