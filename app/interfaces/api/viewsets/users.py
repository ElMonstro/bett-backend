from http import HTTPMethod
from django.contrib.auth import get_user_model

from rest_framework.request import Request
from drf_spectacular.utils import extend_schema
from rest_framework import decorators
from rest_framework import permissions
from rest_framework import status
from rest_framework import viewsets
from rest_framework.response import Response

from rest_framework_simplejwt.views import TokenObtainPairView

from app.application import repository
from app.application.repository import UserRepository
from app.interfaces.api.serializers import users as user_serializers
from app.interfaces.api.serializers.users import examples as user_examples


class LoginView(TokenObtainPairView):
    """Login view."""

    def post(self, request: Request, *args, **kwargs):
        User = get_user_model()
        try:
            serializer = self.get_serializer(data=request.data)
            phone_number = serializer.initial_data.get("phone_number")
            try:
                user = UserRepository.get_user_by_phone_number(phone_number)
            except User.DoesNotExist:
                return Response(
                    {"error": "No active account found" " with the given credentials"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if user.check_password(serializer.initial_data.get("password")):
                if not user.is_active:
                    return Response(
                        {"error": "Account is not active"}, status=status.HTTP_403_FORBIDDEN
                    )
            else:
                raise Exception("Incorrect Phone Number or Password")
        except Exception as e:
            return Response(
                {"error": "Incorrect Phone Number or Password"}, status=status.HTTP_400_BAD_REQUEST
            )

        return super().post(request, *args, **kwargs)


class User(viewsets.ReadOnlyModelViewSet):
    """List all users."""

    serializer_class = user_serializers.User
    http_method_names = ["get", "post"]
    queryset = repository.UserRepository.get_active_players().prefetch_related("groups")

    @decorators.action(
        detail=False,
        methods=[HTTPMethod.GET],
        serializer_class=user_serializers.User,
        permission_classes=[permissions.IsAuthenticated],
    )
    def unverified(self, request):
        """List all users who have not verified their accounts."""
        queryset = repository.UserRepository.get_pending_players()
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        responses={status.HTTP_201_CREATED: user_serializers.User},
        examples=[
            user_examples.user_registration_ok_response_example,
        ],
    )
    @decorators.action(
        detail=False,
        methods=[HTTPMethod.POST],
        serializer_class=user_serializers.UserRegister,
        permission_classes=[permissions.AllowAny],
    )
    def register(self, request):
        """Handle POST request to create a new user."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.process()
        return Response(serializer.response_data, status=status.HTTP_201_CREATED)

    @decorators.action(
        detail=False,
        methods=[HTTPMethod.POST],
        serializer_class=user_serializers.UserVerify,
        permission_classes=[permissions.AllowAny],
    )
    def verify(self, request):
        """Verify user account with OTP."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.process()
        return Response(status=status.HTTP_200_OK)

    @decorators.action(
        detail=False,
        methods=[HTTPMethod.POST],
        serializer_class=user_serializers.UserOTP,
        permission_classes=[permissions.AllowAny],
    )
    def request_otp(self, request):
        """Request user OTP."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.process()
        return Response(status=status.HTTP_200_OK)

    @decorators.action(
        detail=False,
        methods=[HTTPMethod.POST],
        serializer_class=user_serializers.UserRequestPasswordResetOTP,
        permission_classes=[permissions.AllowAny],
    )
    def request_pw_reset_otp(self, request):
        """Request password reset otp."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.process()
        return Response(status=status.HTTP_200_OK)

    @decorators.action(
        detail=False,
        methods=[HTTPMethod.POST],
        serializer_class=user_serializers.UserVerifyPasswordResetOTP,
        permission_classes=[permissions.AllowAny],
    )
    def verify_pw_otp(self, request):
        """Verify password reset OTP."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.process()

        return Response({"access_token": serializer.access_token}, status=status.HTTP_200_OK)

    @decorators.action(
        detail=False,
        methods=[HTTPMethod.POST],
        serializer_class=user_serializers.UserResetPassword,
    )
    def reset_pw(self, request):
        """Reset user password."""
        serializer = self.get_serializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.process()

        return Response(status=status.HTTP_200_OK)

    @decorators.action(
        detail=False,
        methods=[HTTPMethod.GET],
        permission_classes=[permissions.IsAuthenticated],
    )
    def balance(self, request):
        """
        Get user's account balance
        """
        user = request.user
        balance, updated_at = repository.WalletRepository.get_wallet_info(user)
        return Response(
            {
                "balance": balance,
                "updated_at": updated_at,
            },
            status=status.HTTP_200_OK,
        )

    @decorators.action(
        detail=False,
        methods=[HTTPMethod.GET],
        permission_classes=[permissions.IsAuthenticated],
    )
    def bonus_balance(self, request):
        """
        Get user's account balance
        """
        user = request.user
        bonus_balance, updated_at = repository.WalletRepository.get_wallet_bonus(user)
        return Response(
            {
                "bonus_balance": bonus_balance,
                "updated_at": updated_at,
            },
            status=status.HTTP_200_OK,
        )
