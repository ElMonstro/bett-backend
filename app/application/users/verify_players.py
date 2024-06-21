from app.application import commands
from app.data import choices


def process_player_verification(user, otp):
    """Verifies a user by validating OTP token.

    Args:
        user (UUID): User ID
        otp (str): One time password
    """
    command = commands.VerifyOTPToken(
        user=user,
        otp=otp,
        action=choices.Tokens.USER_REGISTRATION,
    )
    command.process()


def process_player_pw_reset(user, otp):
    """Verifies whether a user's password reset OTP is valid.

    Args:
        user (UUID): User ID
        otp (str): One time password
    """
    command = commands.VerifyOTPToken(
        user=user,
        otp=otp,
        action=choices.Tokens.PASSWORD_RESET,
    )
    return command.process()
