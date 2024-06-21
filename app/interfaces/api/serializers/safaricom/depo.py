import logging
import pprint

import aiohttp
from django.conf import settings

# Set up logging
logger = logging.getLogger(__name__)
HTTP_OK = 201
base_url = settings.MPESA_BASE_URL
url_path = f"{base_url}/payment/deposit"


async def deposits(request_data, serializer_class, user) -> tuple[dict, int]:
    """
    Asynchronous function to handle deposit requests.
    Args:
        request_data (dict): The data received in the request.
        serializer_class (Serializer): The serializer class to validate the request data.
        user: The user making the deposit request.
    Returns:
        tuple: A tuple containing the response data and the HTTP status code.
    """
    try:
        # Instantiate the serializer with the request data
        serializer = serializer_class(data=request_data)
        if not serializer.is_valid():
            return serializer.errors, 400

        # Get the validated payload data from the serializer
        validated_data = serializer.validated_data

        # Map the fields to what the external service expects
        payload = {
            "amount": validated_data["amount"],
            "phone_number": validated_data["phone_number"],
        }

        async with aiohttp.ClientSession() as session:  # noqa: SIM117
            async with session.post(url_path, json=payload, timeout=10) as response:
                if response.status == HTTP_OK:
                    # If response is 200, await confirmation without passing data
                    await check_transaction_status(session)
                    return await response.json(), 201

                # If response is not 200, return the error
                return {"error": f"External error: {await response.text()}"}, response.status

    except aiohttp.ClientError as e:
        # Handle any exceptions that occurred during the request
        return {"error": str(e)}, 500


async def check_transaction_status(session):
    """
    Asynchronous function to check the transaction status.
    Args:
        session (aiohttp.ClientSession): The client session object.
    """
    try:
        async with session.post(f"{base_url}/payment/confirmation-url", timeout=2) as response:
            if response.status == HTTP_OK:
                response_data = await response.json()
                logger.info("Response: %s", pprint.pformat(response_data))
                # You can add additional processing here if needed
    except aiohttp.ClientError as e:
        logger.exception("Failed to check transaction status: %s", str(e))  # noqa: TRY401
