from django.conf import settings
from django.core.management.base import BaseCommand
from kombu import Connection

from app.application.messaging.consumers import AppConsumerMixin
from app.application.utils.loggers.standard import AppLogger

LOGGER = AppLogger(__name__)


class Command(BaseCommand):
    """Django management command to setup consumers."""

    help = "Run Consumers"

    def handle(self, *args, **options):
        """Execute the management command.

        Publishes a  message to the broker with relevant metadata`.

        Args:
            args (tuple): Unused. Variable length argument list.
            options (dict): Unused. Command line options for this command.
        """
        with Connection(settings.CELERY_BROKER_URL) as connection:
            try:
                self.stdout.write(self.style.SUCCESS("...Started consumers."))
                worker = AppConsumerMixin(connection)
                worker.run()
            except KeyboardInterrupt:
                worker.shutdown_executor()
                self.stdout.write(self.style.SUCCESS("...Exiting. Good BYE!"))
