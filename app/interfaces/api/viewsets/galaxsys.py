"""
API viewset for handling deposit transactions.

This viewset is responsible for processing requests related to deposits.
It uses the DepositPayloadSerializer to validate the incoming data and
the deposit_url function to process the deposit request.

Actions:
    create_deposit (POST): Handle POST requests for deposit payloads.
"""

import logging
import re
from decimal import Decimal

from django.utils import timezone
from rest_framework import permissions as rest_permissions
from rest_framework import status
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.renderers import JSONRenderer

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


class CustomBalanceJSONRenderer(JSONRenderer):
    def replace_match(self, match):
        value = match.group(1)
        quantized_value = Decimal(value).quantize(Decimal("0.0000"))
        return f'"balance":{quantized_value}'

    def render(self, data, accepted_media_type=None, renderer_context=None):
        has_trailing_zeroes = False
        if isinstance(data, dict):
            for key, value in data.items():
                if key == "balance" and (isinstance(value, Decimal) or isinstance(value, float)):
                    data[key] = Decimal(value).quantize(Decimal("0.0000"))
                    if str(data[key])[-1] == "0":
                        has_trailing_zeroes = True
                if key == "items" and isinstance(value, list):
                    for item in value:
                        balance = item["balance"]
                        if "balance" in item and (isinstance(item["balance"], Decimal) or isinstance(item["balance"], float)):
                            item["balance"] = Decimal(item["balance"]).quantize(Decimal("0.0000"))
                            if str(item["balance"])[-1] == "0":
                                has_trailing_zeroes = True

        processed_by_super = super().render(data, accepted_media_type, renderer_context)
        if has_trailing_zeroes:
            rendered_str = processed_by_super.decode('utf-8')
            pattern = re.compile(r'"balance":(\d+(\.\d+)?)')
            result_string = re.sub(pattern, self.replace_match, rendered_str)
            encoded_result_string = result_string.encode('utf-8')
            return encoded_result_string

        return processed_by_super


class GalaxyViewSet(viewsets.GenericViewSet):
    renderer_classes = [CustomBalanceJSONRenderer]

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
                "detail": detail,
                "currencyId": "KES"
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
        if not user:
            return GalaxyViewSet.customizable_error_response(
                error_code=2, detail="Wrong token"
            )
        balance, updated_at = WalletRepository.get_wallet_info(user)
        timestamp = timezone.now().strftime("%Y%m%d%H%M%S%f")
        signature = Signature.generate_signature(operator_id=None, timestamp=timestamp)
        response = {
            "timestamp": timestamp,
            "errorCode": 1,
            "message": "Success",
            "playerId": user_id,
            "userName": user.username,
            "balance": balance,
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
            raise CustomGalaxsysException(
                error_code=4, detail="Wrong Player Id", extras={
                    "balance": 0.0, "currencyId": "KES"
                }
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
                "balance": balance,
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

        response = []
        extras = {}
        serializer.process(response)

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
        response = []
        serializer.process(response)
        # try:
        #     GalaxsysItemsRepository.create_win_items(
        #         response=response, items=serializer.validated_data["items"]
        #     )
        # except Exception as e:
        #     logger.exception(e)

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
        serializer.process(response)

        # all_or_none = serializer.validated_data.get("all_or_none")
        # if all_or_none:
        #     """
        #     """
        #     try:
        #         GalaxsysItemsRepository.refund_all_or_none_items(
        #             response, serializer.validated_data["items"]
        #         )
        #     except Exception as e:
        #         logger.exception(e)
        # else:
        #     try:
        #         GalaxsysItemsRepository.refund_items(response, serializer.validated_data["items"])
        #     except Exception as e:
        #         logger.exception(e)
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
