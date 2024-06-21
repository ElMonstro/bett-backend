from app.application.utils.loggers.standard import AppLogger

LOGGER = AppLogger(__name__)


def hello_greetings(message):
    """Sample message callback.

    Args:
        message (dict): Message payload
    """
    msg = "Hello Greetings: %s", message
    LOGGER.info(msg)
