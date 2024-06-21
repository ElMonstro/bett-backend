import uuid
from functools import cached_property

import attrs
from rest_framework_simplejwt.tokens import RefreshToken

from app.application import repository
from app.application.commands.base import ICommand
from app.application.exceptions import otps as otps_exception
from app.application.repository import UserRepository
from app.application.utils.loggers import AppLogger
from app.data import choices

LOGGER = AppLogger(__name__)


@attrs.frozen(kw_only=True)
class CreateOTPToken(ICommand):
    """Command issued to create an OTP token.

    Attrs:
        user: The ID of the user.
        action: The action type.
        otp: One time password.
    """

    user: str = attrs.field(validator=attrs.validators.instance_of(uuid.UUID))
    action: str = attrs.field(validator=attrs.validators.in_(choices.Tokens))
    otp: str = attrs.field()

    def process(self):
        """Generate and store OTP Token."""
        return repository.OTPTokenRepository.get_or_create(
            filter_kwargs={"user_id": self.user, "active": True, "action": self.action},
            default_kwargs={
                "code": self.otp,
                "action": self.action,
            },
        )


@attrs.frozen(kw_only=True)
class VerifyOTPToken(CreateOTPToken):
    """Command issued to verify an OTP token.

    Attrs:
        user: The ID of the user.
        action: The action type.
        otp: One time password.
    """

    def process(self):
        """
        if self.action == choices.Tokens.PASSWORD_RESET is true,
         generate and send back an access token.
        else Verify, activate user and invalidate OTP Token.
        """
        active_token = repository.OTPTokenRepository.get_user_active(
            user=self.user, action=self.action
        )
        if not active_token:
            msg = "Requested user does not have an active token."
            raise otps_exception.InvalidOTPError(msg)

        conditions = [
            active_token.valid_otp,
            active_token.code == self.otp,
            active_token.action == self.action,
        ]

        if all(conditions):
            if self.action == choices.Tokens.PASSWORD_RESET:
                repository.OTPTokenRepository.invalidate_token(pk=active_token.pk)
                try:
                    user_object = UserRepository.get_user_by_id(user_id=self.user)
                    access_token = RefreshToken.for_user(user_object).access_token
                    access_token["pw_reset"] = True  # add claim for password reset
                    return str(access_token)
                except Exception as e:
                    msg = (
                        f"exception occurred creating an access "
                        f"token for user: {self.user} error: {e!s}"
                    )
                    LOGGER.exception(msg)

            elif self.action == choices.Tokens.USER_REGISTRATION:
                repository.UserRepository.activate_user(pk=self.user)
                repository.OTPTokenRepository.invalidate_token(pk=active_token.pk)
        else:
            msg = "Invalid OTP or action"
            raise otps_exception.InvalidOTPError(msg)
        return None

    @cached_property
    def user_object(self):
        """Get a user by ID."""
        return repository.UserRepository.get_by_pk(self.user)
