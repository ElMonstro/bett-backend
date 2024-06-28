from rest_framework import decorators
from rest_framework import permissions as rest_permissions
from rest_framework import status
from rest_framework import viewsets
from rest_framework.response import Response

from app.application.repository import RoundsRepository
from app.application.repository import UserRepository
from app.application.repository.stp.stptransactions import STPTransactionRepository
from app.application.repository.wallets import WalletRepository
from app.application.utils.loggers import AppLogger
from app.application.utils.tokens import TransientToken
from app.data import choices
from app.data.choices import Currencies
from app.data.choices.stp.stp_transactions import STPTransactionTypes
from app.data.models import User
from app.interfaces.api.permissions.stp.api_access import IsProvidedWithValidAPIKey
from app.interfaces.api.serializers.stp.credit import STPCreditTransactionSerializer
from app.interfaces.api.serializers.stp.debit import STPDebitTransactionSerializer

LOGGER = AppLogger(__name__)


class Stp(viewsets.GenericViewSet):
    @classmethod
    def invalid_token_response(cls):
        """
        Helper method to return a standard invalid token response
        """
        return Response(
            {
                "message": "Token is not valid",
            },
            status=status.HTTP_401_UNAUTHORIZED,
        )

    @decorators.action(
        methods=["GET"],
        detail=False,
        permission_classes=[
            rest_permissions.AllowAny,
        ],
        authentication_classes=[
            IsProvidedWithValidAPIKey,
        ],
        url_path="player",
    )
    def player(self, request):
        """
        view function for getting player information based on token value passed
        in header
        """
        token = request.headers.get("x-stp-token")
        if not token:
            return Stp.invalid_token_response()
        cache_token = TransientToken.validate_and_refresh_token(token)
        if not cache_token:
            return Stp.invalid_token_response()

        account_id = TransientToken.get_user(cache_token)
        user = UserRepository.get_user_by_id(account_id)
        balance, updated_at = WalletRepository.get_wallet_info(user)
        return Response(
            {
                "accountId": f"{account_id}",
                "displayName": f"{user.name}",
                "balance": {
                    "amount": int(balance * 100),  # balance is in cents
                    "currency": Currencies.KES,
                    "updatedOn": updated_at,
                },
            },
            status=status.HTTP_200_OK,
        )

    @decorators.action(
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
        user_id = request.user.id
        token = TransientToken.validate_and_refresh_token_for_user(user_id)
        if not token:
            token = TransientToken.generate_token_for_user(user_id)
        return Response({"token": token}, status=status.HTTP_201_CREATED)

    @decorators.action(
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


class STPWallet(viewsets.GenericViewSet):
    def not_modified_response(self):
        return Response(
            status=status.HTTP_304_NOT_MODIFIED,
        )

    @decorators.action(
        methods=["POST"],
        detail=False,
        serializer_class=STPDebitTransactionSerializer,
        permission_classes=[
            rest_permissions.AllowAny,
        ],
        authentication_classes=[
            IsProvidedWithValidAPIKey,
        ],
        url_path="(?P<account_id>[^/.]+)/debit",
    )
    def debit(self, request, account_id=None):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated_data = serializer.validated_data
        token = request.headers.get("x-stp-token")
        if not token:
            response = Stp.invalid_token_response()
        else:
            cache_token = TransientToken.validate_and_refresh_token(token)
            if not cache_token:
                response = Stp.invalid_token_response()
            else:
                user_id = TransientToken.get_user(cache_token)
                user = UserRepository.get_user_by_id(user_id)
                if str(user_id) != account_id:
                    response = Response(
                        {
                            "Detail": "accountId does not match provided token",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                else:
                    transaction_type = STPTransactionTypes.DEBIT.value
                    validated_data["transaction_type"] = transaction_type
                    stake = validated_data["stake"]
                    validated_data["stake_amount"] = stake.get("amount")
                    try:
                        (
                            transaction_timestamp,
                            transaction_id,
                            balance,  # balance is in cents
                            updated_at,
                        ) = STPTransactionRepository.create_stp_transaction(
                            user=UserRepository.get_user_by_id(user_id),
                            **validated_data,
                        )
                        RoundsRepository.create_round(
                            user=user,
                            provider_round_id=transaction_id,
                            win_amount=validated_data.get("payout_amount"),
                            game_id=validated_data.get("game_id"),
                            provider="stp",
                            round_type=choices.RoundTypes.BET,
                            occurred_at=transaction_timestamp,
                        )

                    except ValueError as e:
                        if str(e) == "duplicate transaction id":
                            response = Response(status=status.HTTP_304_NOT_MODIFIED)
                        elif str(e) == "Insufficient funds":
                            response = Response(
                                {
                                    "message": "Insufficient funds",
                                },
                                status=status.HTTP_402_PAYMENT_REQUIRED,
                            )
                        else:
                            response = Response(status=status.HTTP_304_NOT_MODIFIED)
                    else:
                        response = Response(
                            {
                                "operatorTransactionId": transaction_id,
                                "balance": {
                                    "amount": balance,
                                    "currency": stake.get("currency"),
                                    "updatedOn": updated_at,
                                },
                                "timestamp": transaction_timestamp,
                            },
                            status=status.HTTP_200_OK,
                        )
        return response

    @decorators.action(
        methods=["POST"],
        detail=False,
        serializer_class=STPCreditTransactionSerializer,
        permission_classes=[
            rest_permissions.AllowAny,
        ],
        authentication_classes=[IsProvidedWithValidAPIKey],
        url_path="(?P<account_id>[^/.]+)/credit",
    )
    def credit(self, request, account_id=None):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            # check whether account with associated accountID exists within our DB
            user = UserRepository.get_user_by_id(account_id)
            validated_data = serializer.validated_data
            transaction_type = STPTransactionTypes.CREDIT.value
            payout = validated_data["payout"]
            validated_data["payout_amount"] = payout.get("amount")
            validated_data["transaction_type"] = transaction_type
            is_free_round = validated_data.get("is_free_round")
            try:
                (
                    transaction_timestamp,
                    transaction_id,
                    balance,  # balance is in cents
                    updated_at,
                ) = STPTransactionRepository.create_stp_transaction(user=user, **validated_data)
                RoundsRepository.create_round(
                    user=user,
                    provider_round_id=transaction_id,
                    win_amount=validated_data.get("payout_amount"),
                    game_id=validated_data.get("game_id"),
                    provider="stp",
                    round_type=choices.RoundTypes.FREE_ROUND
                    if is_free_round
                    else choices.RoundTypes.WIN,
                    occurred_at=transaction_timestamp,
                )
            except ValueError as e:
                if str(e) == "duplicate transaction id":
                    return Response(status=status.HTTP_304_NOT_MODIFIED)
                return Response(status=status.HTTP_304_NOT_MODIFIED)
        except User.DoesNotExist:
            return Response(
                {
                    "message": "User not found",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            {
                "operatorTransactionId": transaction_id,
                "balance": {
                    "amount": balance,
                    "currency": payout.get("currency"),
                    "updatedOn": updated_at,
                },
                "timestamp": transaction_timestamp,
            },
            status=status.HTTP_200_OK,
        )

    @decorators.action(
        methods=["GET", "DELETE"],
        detail=False,
        permission_classes=[
            rest_permissions.AllowAny,
        ],
        authentication_classes=[
            IsProvidedWithValidAPIKey,
        ],
        url_path="(?P<account_id>[^/.]+)/(?P<transaction_id>[^/.]+)",
    )
    def fetch_transaction(self, request, account_id=None, transaction_id=None):
        # check whether account with associated accountID exists within our DB
        try:
            user = UserRepository.get_user_by_id(account_id)
            if not user:
                return Response(
                    {
                        "message": "User not found",
                    },
                    status=status.HTTP_404_NOT_FOUND,
                )
            transaction = STPTransactionRepository.get_stp_transaction_by_id(transaction_id)
            if not transaction:
                return Response(
                    {
                        "message": "Transaction ID could not be found",
                    },
                    status=status.HTTP_404_NOT_FOUND,
                )
            balance, updated_on = WalletRepository.get_wallet_info(
                user=user
            )  # getting user balance
            # from wallet repo, so conversion necessary
            if request.method == "GET":
                if transaction.transaction_type == STPTransactionTypes.CREDIT.value:
                    response = Response(
                        {
                            "operatorTransactionId": transaction.identifier,
                            "balance": {
                                "amount": int(balance * 100),
                                "currency": transaction.payout.get("currency"),
                                "updatedOn": updated_on,
                            },
                            "timestamp": transaction.timestamp,
                        },
                        status=status.HTTP_200_OK,
                    )
                elif transaction.transaction_type == STPTransactionTypes.DEBIT.value:
                    response = Response(
                        {
                            "operatorTransactionId": transaction.identifier,
                            "balance": {
                                "amount": int(balance * 100),
                                "currency": transaction.stake.get("currency"),
                                "updatedOn": updated_on,
                            },
                            "timestamp": transaction.timestamp,
                        },
                        status=status.HTTP_200_OK,
                    )
            elif transaction.reverted:
                response = self.not_modified_response()
            else:
                (
                    transaction_timestamp,
                    transaction_identifier,
                    balance,
                    updated_at,
                ) = STPTransactionRepository.revert_transaction_for_user(
                    transaction_id=transaction_id,
                    user=user,
                )
                transaction.refresh_from_db()
                if transaction.reverted:
                    response = Response(
                        {
                            "operatorTransactionId": transaction_identifier,
                            "balance": {
                                "amount": balance,
                                "currency": "KES",
                                "updatedOn": updated_at,
                            },
                            "timestamp": transaction_timestamp,
                        },
                        status=status.HTTP_200_OK,
                    )
        except User.DoesNotExist:
            response = self.not_modified_response()

        return response
