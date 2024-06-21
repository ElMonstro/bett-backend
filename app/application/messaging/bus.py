"""This module contains the message bus that abstracts the pika publisher."""

import queue

from django.utils import timezone

from app.application.messaging.constants import PREFIX
from app.application.messaging.constants import SCHEMA
from app.application.messaging.publishers import publish_message
from app.application.utils import validators as custom_validators
from app.application.utils.ulids import get_ulid


class MessageBus:
    """A simple event bus for publishing events using a pika publisher.

    The MessageBus is responsible for managing event subscriptions and publications.

    Usage:
    - Initialize an instance of MessageBus.
    - Subscribe to events with payloads using the 'subscribe' method.
    - Publish events using the 'publish' method, which dispatches all subscribed payloads.

    Example:
    ```python
    message_bus = MessageBus()
    message_bus.subscribe({'topic': 'your_topic', 'payload': {...}})
    message_bus.publish()  # Dispatches the subscribed message payloads.
    ```

    Methods:
    - `subscribe(payload: dict)`: Subscribe to a message payload.
    - `publish()`: Dispatch all subscribed message payloads.
    - `_publish(payload)`: Internal method to publish a payload to the pika publisher.

    Attributes:
        subscribers (queue.Queue): A queue to store subscribed message payloads.
    """

    def __init__(self):
        """Initialize messages."""
        self.messages = queue.Queue()

    def subscribe(self, message: dict):
        """Subscribe the message payload."""
        custom_validators.JsonSchemaValidator(SCHEMA).validate("message", message)
        message.setdefault("timestamp", timezone.now())
        message.setdefault("message_id", get_ulid())
        self.messages.put(message)

    def publish(self):
        """Publish the payloads subscribed."""
        while not self.messages.empty():
            payload = self.messages.get()
            self._publish(payload)

    def _publish(self, message):
        """Publish a message payload to pika publisher.

        This method utilizes the helper 'publish_message' to do the publishing. 'publish_message'
        in turn implements the pika publisher.
        """
        routing_key = PREFIX + "_" + message["worker"] + "_routing_key"
        publish_message(message=message, routing_key=routing_key)
