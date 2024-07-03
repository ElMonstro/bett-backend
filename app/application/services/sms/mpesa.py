from django.conf import settings
from rest_framework import status

from app.application.services.base import IService
from app.application.utils.loggers import AppLogger
from app.application.utils.request_factory import AppRequestFactory

LOGGER = AppLogger(__name__)


class MpesaSMSService(IService):
    """
    A class representing the Bulk SMS service.

    Attributes:
        api_key (str): The API key for the Bulk SMS service.
        sender_name (str): The sender name for the Bulk SMS service.
        url (str): The URL for the Bulk SMS service.

    Methods:
        send_sms(message, recipient): Sends an SMS using the Bulk SMS service.
    """

    api_key = settings.BULKSMS_API_KEY
    sender_name = settings.BULKSMS_SENDER_PROMOTIONAL
    url = settings.BULKSMS_URL

    timeout = 120

    def __init__(self, message: str, recipient: str):
        """
        Initialize service with SMS details.

        Args:
            message (str): Message body
            recipient (str): Phone number receiving the message
        """
        self.message = message
        self.recipient = recipient

    def process(self):
        """Sends an SMS using the Bulk SMS service."""
        response = self.post_request()
        self.handle_response(response)

    def post_request(self):
        """Sends a POST request with the given payload to an endpoint."""
        return self.request_factory.post(
            self.url,
            json=self.prepare_payload,
            timeout=self.timeout,
            verify=False,
        )

    @property
    def request_factory(self):
        """Get the request factory to use."""
        return AppRequestFactory(retry=True)

    def handle_response(self, response):
        """Handles the response from the SMS service."""
        if response.status_code == status.HTTP_200_OK:
            msg = f"SMS sent successfully to {self.recipient}"
            LOGGER.info(msg)
        else:
            msg = f"Failed to send SMS to {self.recipient}. Error: {response.text}"
            LOGGER.error(msg)

    @property
    def prepare_payload(self):
        """Prepares the payload for the SMS request."""
        return {
            "mobile": self.recipient,
            "response_type": "json",
            "sender_name": self.sender_name,
            "service_id": 0,
            "message": self.message,
            "h_api_key": self.api_key,
        }
