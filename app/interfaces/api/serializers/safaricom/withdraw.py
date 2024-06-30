"""
Module for handling deposit requests.

"""

import logging
from decimal import Decimal

import requests
from django.conf import settings
from rest_framework import status

from app.application.repository.wallets import WalletRepository

# Set up logging
logger = logging.getLogger(__name__)

HTTP_OK = 201
base_url = settings.MPESA_BASE_URL
url_path = f"{base_url}/payment/withdraw"


def withdrawer_url(request_data, serializer_class, user):
    """
    Function to handle withdraw requests.

    Args:
        request_data (dict): The data received in the request.
        serializer_class (Serializer): The serializer class to validate the request data.
        url_path (str): The path for the external URL.

    Returns:
    """
    try:
        # Instantiate the serializer with the request data
        serializer = serializer_class(data=request_data)
        if not serializer.is_valid():
            # Return the serializer errors with a 400 Bad Request status
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        # Get the validated payload data from the serializer
        validated_data = serializer.validated_data
        # Get the user's wallet
        wallet = WalletRepository.get_wallet_info(user)[0]

        # Ensure wallet is a Decimal
        if not isinstance(wallet, Decimal):
            return {"error": "Invalid wallet data"}, status.HTTP_400_BAD_REQUEST

        # Convert amount to Decimal for comparison
        withdraw_amount = Decimal(str(validated_data["amount"]))

        # Check if the user has enough balance
        if wallet < withdraw_amount:
            return {"error": "Insufficient balance"}, status.HTTP_400_BAD_REQUEST

        # Map the fields to what the external service expects
        payload = {
            "phone_number": validated_data["phone_number"],
            "amount": validated_data["amount"],
        }

        # Send the payload to the external URL with a timeout of 10 seconds
        response = requests.post(url_path, json=payload, timeout=10)

        # Check if the response status code is HTTP 200 OK
        if response.status_code == HTTP_OK:
            return response.json(), 201

        # Return the response text with the status code
        return {"error": f"External error: {response.text}"}, response.status_code  # noqa: TRY300

    except requests.exceptions.RequestException as e:
        # Handle any exceptions that occurred during the request
        return {"error": str(e)}, status.HTTP_500_INTERNAL_SERVER_ERROR
