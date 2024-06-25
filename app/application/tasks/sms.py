from celery import shared_task

from app.application.services import sms as sms_services
from app.application.utils import phone_numbers


@shared_task
def send_sms(phone_number, code):
    """Asynchronously sends an SMS message to a specified phone number with a verification code.
    Args:
        phone_number (str): The recipient's phone number in international format.
        code (str): The verification code to be included in the SMS message.
    """
    message = code
    recipient = phone_numbers.prefix_plus_to_double_zero(phone_number)
    sms_services.BulkSMSService(message=message, recipient=recipient).process()


@shared_task
def send_payment_success(phone_number, code):
    """Asynchronously sends an SMS message to a specified phone number with a verification code.
    Args:
        phone_number (str): The recipient's phone number in international format.
        code (str): The verification code to be included in the SMS message.
    """
    message = code
    recipient = phone_number
    sms_services.BulkSMSService(message=message, recipient=recipient).process()

