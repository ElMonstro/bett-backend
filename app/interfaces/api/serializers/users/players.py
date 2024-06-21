from phonenumber_field import serializerfields as phone_fields
from rest_framework import serializers
from rest_framework import validators
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import AccessToken

from app.application import repository
from app.application.exceptions.otps import InvalidOTPError
from app.application.users.register_players import process_player_registration
from app.application.users.register_players import process_player_token_request
from app.application.users.verify_players import process_player_pw_reset
from app.application.users.verify_players import process_player_verification
from app.application.utils.loggers.standard import AppLogger
from app.interfaces.api.serializers.exceptions import InternalServerError
from app.interfaces.api.serializers.users.roles import Roles

LOGGER = AppLogger(__name__)


class UserRegister(serializers.Serializer):
    """Serializer used when registering a new user.

    Attrs:
       phone_number: The phone number of the user.
       password: The password of the user.
    """

    phone_number = phone_fields.PhoneNumberField(
        validators=[
            validators.UniqueValidator(
                queryset=repository.UserRepository.queryset(),
            ),
        ],
    )
    password = serializers.CharField(write_only=True, style={"input_type": "password"})

    def process(self):
        """Creates user with validated data."""
        validated_data = self.validated_data
        player = process_player_registration(
            phone_number=validated_data.get("phone_number"),
            password=validated_data.get("password"),
        )
        self.response_data = User(instance=player).data


class User(serializers.ModelSerializer):
    """Serializer used when listing all users.

    Attrs:
       roles: The roles of the user.
    """

    roles = Roles(source="groups", many=True)

    class Meta:
        model = repository.UserRepository.model
        fields = ["id", "username", "phone_number", "roles"]


class UserVerify(serializers.Serializer):
    """Serializer used when verifying a user account.

    Attrs:
       phone_number: The phone number of the user.
       otp: One time password sent to the user.
    """

    phone_number = phone_fields.PhoneNumberField()
    otp = serializers.CharField()

    def process(self):
        """Handle user account verification."""
        try:
            process_player_verification(
                otp=self.validated_data.get("otp"),
                user=repository.UserRepository.get_user_by_phone_number(
                    self.validated_data.get("phone_number"),
                ).pk,
            )
        except InvalidOTPError as err:
            msg = "Invalid OTP code. Request data: %s", self.validated_data
            LOGGER.info(msg)
            raise serializers.ValidationError({"otp": "Invalid OTP code."}) from err
        except repository.UserRepository.model.DoesNotExist as err:
            msg = (
                "User with phone number does not exist. Request data: %s",
                self.validated_data,
            )
            LOGGER.info(msg)
            raise serializers.ValidationError(
                {"phone_number": "Phone number not registered."},
            ) from err
        except Exception as err:
            msg = "Got unexpected error while processing request. Error: %s", err
            LOGGER.exception(msg)
            raise InternalServerError from err


class UserOTP(serializers.Serializer):
    """Serializer used when requesting a user OTP.

    Attrs:
       phone_number: The phone number of the user.
    """

    phone_number = phone_fields.PhoneNumberField()

    def process(self):
        """Handle user otp request."""
        try:
            process_player_token_request(
                user=repository.UserRepository.get_user_by_phone_number(
                    self.validated_data.get("phone_number"),
                ),
            )
        except repository.UserRepository.model.DoesNotExist as err:
            # user does not exist
            msg = (
                "User with phone number does not exist. Request data: %s",
                self.validated_data,
            )
            LOGGER.info(msg)
            raise serializers.ValidationError(
                {"phone_number": "Phone number not registered."},
            ) from err
        except Exception as err:
            msg = "Got unexpected error while processing request. Error: %s", err
            LOGGER.exception(msg)
            raise InternalServerError from err


class UserRequestPasswordResetOTP(serializers.Serializer):
    """Serializer used when requesting a user password reset.

    Attrs:
       phone_number: The phone number of the user.
    """

    phone_number = phone_fields.PhoneNumberField()

    def process(self):
        """Handle user password reset request."""
        try:
            user = repository.UserRepository.get_user_by_phone_number(
                self.validated_data.get("phone_number"),
            )
            process_player_token_request(
                user=user,
                pw_reset=True,
            )
        except repository.UserRepository.model.DoesNotExist as err:
            # user does not exist
            msg = (
                "User with phone number does not exist. Request data: %s",
                self.validated_data,
            )
            LOGGER.info(msg)
            raise serializers.ValidationError(
                {"phone_number": "Phone number not registered."},
            ) from err
        except Exception as err:
            msg = "Got unexpected error while processing request. Error: %s", err
            LOGGER.exception(msg)
            raise InternalServerError from err


class UserVerifyPasswordResetOTP(serializers.Serializer):
    """Serializer used when verifying a user password reset OTP.

    Attrs:
       phone_number: The phone number of the user.
       otp: One time password sent to the user.
    """

    phone_number = phone_fields.PhoneNumberField()
    otp = serializers.CharField()

    def process(self):
        """Handle user password reset OTP verification."""
        try:
            user = repository.UserRepository.get_user_by_phone_number(
                self.validated_data.get("phone_number"),
            )
            self.access_token = process_player_pw_reset(
                otp=self.validated_data.get("otp"),
                user=user.id,
            )
        except InvalidOTPError as err:
            msg = "Invalid token. Request data: %s", self.validated_data
            LOGGER.info(msg)
            raise serializers.ValidationError({"otp": "Invalid OTP code."}) from err
        except repository.UserRepository.model.DoesNotExist as err:
            msg = (
                "User with phone number does not exist. Request data: %s",
                self.validated_data,
            )
            LOGGER.info(msg)
            raise serializers.ValidationError(
                {"phone_number": "Phone number not registered."},
            ) from err
        except Exception as err:
            msg = "Got unexpected error while processing request. Error: %s", err
            LOGGER.exception(msg)
            raise InternalServerError from err


class UserResetPassword(serializers.Serializer):
    """Serializer used when resetting a user password.

    Attrs:
       password: The new password of the user.
    """

    password = serializers.CharField(write_only=True, style={"input_type": "password"})

    def check_access_token_pw(self, access_token):
        """Check if access token is for password reset."""
        if not access_token.get("pw_reset"):
            raise TokenError
        return True

    def process(self):
        """Handle user password reset."""
        try:
            request = self.context.get("request")
            token = request.auth
            user = request.user
            password = self.validated_data.get("password")
            access = AccessToken(str(token))

            if self.check_access_token_pw(access):
                repository.UserRepository.update_user_password(user, password)
        except TokenError as err:
            msg = "Token is invalid or expired"
            raise serializers.ValidationError({"Detail": msg}) from err
        except Exception as err:
            msg = "Got unexpected error while processing request. Error: %s", err
            LOGGER.exception(msg)
            raise InternalServerError from err
