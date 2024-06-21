import json
from urllib.parse import urlencode

import pika
from django.conf import settings
from pika import exceptions as pika_exceptions
from rest_framework import status

from app.application.messaging.constants import DEFAULT_EXCHANGE
from app.application.messaging.constants import SCHEMA
from app.application.utils import validators as custom_validators
from app.application.utils.loggers.standard import AppLogger

LOGGER = AppLogger(__name__)
DELIVERY_MODE = pika.DeliveryMode.Persistent
CONTENT_TYPE = "application/json"
CONTENT_ENCODING = "utf-8"
HEARTBEAT_TIMEOUT = 0
BLOCKED_CONNECTION_TIMEOUT = 10000
CONNECTION_ATTEMPTS = 5
RETRY_DELAY = 1
URL = settings.CELERY_BROKER_URL
QUERY_PARAMS = {
    "heartbeat": HEARTBEAT_TIMEOUT,
    "blocked_connection_timeout": BLOCKED_CONNECTION_TIMEOUT,
    "connection_attempts": CONNECTION_ATTEMPTS,
    "retry_delay": RETRY_DELAY,
}


class _Connection:
    """Pika blocking connection context manager."""

    def __init__(self) -> None:
        query_string = f"?{urlencode(QUERY_PARAMS)}"
        self.url = URL + query_string

    def __enter__(self):
        self.connection = pika.BlockingConnection(pika.URLParameters(self.url))
        return self.connection

    def __exit__(self, exception_type, exception_val, trace):
        self.connection.process_data_events()
        self.connection.close()


def basic_properties(message_id):
    """Create and return a pika.BasicProperties object."""
    return pika.BasicProperties(
        delivery_mode=DELIVERY_MODE,
        content_type=CONTENT_TYPE,
        content_encoding=CONTENT_ENCODING,
        message_id=message_id,
    )


def publish_message(message, routing_key):
    """Publish message to rabbitMQ."""
    exchange = DEFAULT_EXCHANGE
    custom_validators.JsonSchemaValidator(SCHEMA).validate("message", message)
    message_id = message["message_id"]
    msg_properties = basic_properties(message_id)

    with _Connection() as connection:
        channel = connection.channel()
        channel.add_on_return_callback(on_return_callback)
        channel.confirm_delivery()
        basic_publish(channel, message, exchange, routing_key, msg_properties)
        msg = "Published message: %s and delivery confirmed", message
        LOGGER.info(msg)


def basic_publish(channel, message, exchange, routing_key, msg_properties):
    """Publish a message to RabbitMQ by invoking the Publish.Basic command."""
    try:
        channel.basic_publish(
            exchange=exchange,
            routing_key=routing_key,
            body=json.dumps(message),
            mandatory=True,
            properties=msg_properties,
        )
    except pika_exceptions.UnroutableError:
        on_unroutable_error(message)
    except pika_exceptions.ChannelClosedByBroker as exc:
        on_channel_closed_by_broker(exchange, exc)


def on_return_callback(channel, method, properties, body):
    """Configure callback invoked when a published message is returned by the broker.

    See Also:
    RabbitMQ `mandatory` flag: https://www.rabbitmq.com/publishers.html#unroutable
    """
    kwargs = {"method": method, "properties": properties, "body": body}
    msg = ("Message was returned by the broker. %s", kwargs)
    LOGGER.exception(msg)


def on_unroutable_error(message):
    """Handle the case where delivery could not be confirmed for a message."""
    msg = "Delivery could not be confirmed for message: %s", message
    LOGGER.exception(msg)


def on_channel_closed_by_broker(exchange, exception):
    """Handle the case where the channel is closed by the broker."""
    if exception.reply_code == status.HTTP_404_NOT_FOUND:
        msg = ("Failed to publish to exchange %s. Exception: %s", exchange, exception)
        LOGGER.exception(msg)
    else:
        msg = "Got unexpected error: %s", exception
        LOGGER.exception(msg)
