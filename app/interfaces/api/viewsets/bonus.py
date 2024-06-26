# views.py
from django.db import transaction
from rest_framework import status
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from app.application.repository.wallets import WalletRepository
from app.interfaces.api.serializers import bonus as bonus_serializers


class BonusViewSet(viewsets.GenericViewSet):
    @action(
        detail=False, methods=["post"], serializer_class=bonus_serializers.BonusBalanceSerializer
    )
    @transaction.atomic
    def credit_balance(self, request):
        """
        Add bonus balance to user's wallet.
        """
        serializer = bonus_serializers.BonusBalanceSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            amount = serializer.validated_data["amount"]
            user = request.user
            new_balance = WalletRepository.add_bonus_balance(user, amount)
            return Response(
                {
                    "ResultCode": 0,
                    "ResultDesc": "Bonus balance added successfully",
                    "NewBonusBalance": new_balance,
                },
                status=status.HTTP_200_OK,
            )
        except ValueError as exc:
            return Response(
                {"ResultCode": 1, "ResultDesc": f"Error adding bonus balance: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as exc:  # noqa: BLE001
            return Response(
                {"ResultCode": 2, "ResultDesc": f"Error: {exc}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @action(
        detail=False, methods=["post"], serializer_class=bonus_serializers.BonusBalanceSerializer
    )
    @transaction.atomic
    def debit_bonus(self, request):
        """
        Deduct bonus balance from user's wallet.
        """
        serializer = bonus_serializers.BonusBalanceSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            amount = serializer.validated_data["amount"]
            user = request.user
            new_balance = WalletRepository.deduct_bonus_balance(user, amount)
            return Response(
                {
                    "ResultCode": 0,
                    "ResultDesc": "Bonus balance deducted successfully",
                    "NewBonusBalance": new_balance,
                },
                status=status.HTTP_200_OK,
            )
        except ValueError as exc:
            return Response(
                {"ResultCode": 1, "ResultDesc": f"Error deducting bonus balance: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as exc:  # noqa: BLE001
            return Response(
                {"ResultCode": 2, "ResultDesc": f"Error: {exc}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
