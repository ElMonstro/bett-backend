from concurrent.futures import ThreadPoolExecutor
from functools import partial

from django.conf import settings
from kombu import Consumer
from kombu import Exchange
from kombu import Queue
from kombu.mixins import ConsumerMixin

from app.application.messaging.constants import DEFAULT_DEAD_LETTER_EXCHANGE
from app.application.messaging.constants import DEFAULT_EXCHANGE
from app.application.messaging.constants import PREFIX
from app.application.utils.lazy_import import LazyImport
from app.application.utils.loggers.standard import AppLogger

LOGGER = AppLogger(__name__)


class AppConsumer(Consumer):
    def __init__(self, **kwargs):
        executor = kwargs.pop("executor")
        super().__init__(**kwargs)
        self.executor = executor

    def receive_async(self, callback_func, body, message):
        """Run the synchronous callback in a thread pool and await its completion."""
        try:
            callback_func(body)
        except Exception as exc:
            msg = "Message rejected on error: %s.", exc
            LOGGER.exception(msg)
            message.reject()
        else:
            msg = "Message successfully processed."
            LOGGER.info(msg)
            message.ack()

    def receive(self, body, message):
        callbacks = self.callbacks
        if not callbacks:
            msg = "Consumer does not have any callbacks"
            raise NotImplementedError(msg)

        func = partial(self.receive_async, callbacks[0], body, message)
        self.executor.submit(func)


class AppConsumerMixin(ConsumerMixin):
    def __init__(self, connection):
        self.connection = connection
        self.executor = ThreadPoolExecutor(max_workers=15)

    def get_consumers(self, Consumer, channel):  # noqa: N803
        return AppConsumerFactory(
            channel=channel,
            config_object=settings.CONSUMERS_CONFIG,
            executor=self.executor,
        ).get_consumers()

    def shutdown_executor(self):
        if self.executor:
            self.executor.shutdown(wait=True)
            msg = "Shared executor shut down gracefully."
            LOGGER.info(msg)


class AppConsumerFactory:
    _prefix = PREFIX

    def __init__(self, channel, config_object: list[dict], executor) -> None:
        self.channel = channel
        self.executor = executor
        self.config_object = config_object
        self.exchange = self.build_exchange(DEFAULT_EXCHANGE)
        self.dlx_exchange = self.build_exchange(DEFAULT_DEAD_LETTER_EXCHANGE)

    def get_consumers(self):
        return [self.build_consumer(config) for config in self.config_object]

    def build_consumer(self, config):
        _worker = config["worker"]
        worker = f"{self._prefix}_{_worker}"
        callback = LazyImport(config["callback"]).get()

        consumer = AppConsumer(
            channel=self.channel,
            queues=[self.build_queue(worker)],
            callbacks=[callback],
            executor=self.executor,
        )

        msg = f"Registered consumer: {worker}"
        LOGGER.info(msg)

        return consumer

    def build_queue(self, worker):
        dlk = self.build_dead_letter(worker)

        return Queue(
            name=f"{worker}_queue",
            exchange=self.exchange,
            routing_key=f"{worker}_routing_key",
            queue_arguments={
                "x-dead-letter-exchange": self.dlx_exchange.name,
                "x-dead-letter-routing-key": dlk,
            },
        )

    def build_exchange(self, name):
        return Exchange(
            name=name,
            type="topic",
            durable=True,
        )

    def build_dead_letter(self, worker):
        routing_key = f"{worker}_dead_letter_routing_key"

        Queue(
            name=f"{worker}_dead_letter_queue",
            exchange=self.dlx_exchange,
            routing_key=routing_key,
        ).bind(self.channel).declare()

        return routing_key
