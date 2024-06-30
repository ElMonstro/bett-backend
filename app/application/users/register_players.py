import logging

from app.application import commands
from app.application.tasks.sms import send_sms
from app.application.utils.otps import TimeOTP
from app.data import choices

LOGGER = logging.getLogger(__name__)


def process_player_registration(phone_number, password):
    """Registers a new player and sends them an SMS with an OTP token.

    This function encapsulates the process of player registration,
    including:
    * creating a new user account with the provided phone number and password,
    * generating an OTP token for the user
    * sending the token via SMS to the user's phone number.

    Args:
        phone_number (str): The phone number of the player to register. Must be unique.
        password (str): The password for the new player's account.

    Returns:
        The newly created User instance.
    """
    user = register_player(phone_number=phone_number, password=password)
    token = generate_player_token(user=user)
    send_sms_async(user.phone_number, token.code)
    return user

def send_sms_async(phone_number, code):
    """Asynchronously sends an SMS message to a specified phone number with a verification code.
    Args:
        phone_number (str): The recipient's phone number in international format.
        code (str): The verification code to be included in the SMS message.
    """
    try:
        send_sms(phone_number, code)
    except Exception:  # pylint: disable=broad-except
        LOGGER.exception("SMS service is down")        
        # Here, we're logging the error but not raising an exception
        # This prevents the SMS error from affecting the main process

def register_player(*, phone_number, password):
    """Creates a new user account with the specified phone number and password.

    This function wraps the command to create a new user, ensuring that the user
    is registered with the necessary credentials.

    Args:
        phone_number (str): The phone number to associate with the new user account.
        password (str): The password for the new user account.

    Returns:
        The newly created User instance.
    """
    user = commands.CreateUser(
        phone_number=phone_number,
        password=password,
    )
    return user.process()


def generate_player_token(*, user, pw_reset=False):
    """Generates a one-time password (OTP) token for a user.
    if pw_reset is True, the token is generated for password reset,
    otherwise it is generated for user registration.

    This function encapsulates the command to create an OTP token for the user,
    setting the action to indicate that the token is for user registration. The
    OTP is generated using a time-based OTP algorithm.

    Args:
        user: The User instance for which to generate an OTP token.
        pw_reset: A boolean flag indicating whether the token is for password reset.
    Returns:
        The newly created OTP token instance.
    """

    action = choices.Tokens.PASSWORD_RESET if pw_reset else choices.Tokens.USER_REGISTRATION
    token = commands.CreateOTPToken(
        user=user.pk,
        otp=TimeOTP.generate(),
        action=action,
    )
    return token.process()


def process_player_token_request(*, user, pw_reset=False):
    """
    Encapsulates the process of creating an OTP and sending it to a non-verified user
    """
    token = generate_player_token(user=user, pw_reset=pw_reset)
    send_sms(user.phone_number, token.code)
