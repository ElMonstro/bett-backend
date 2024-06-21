from django.conf import settings

PREFIX = settings.PROJECT_ENVIRONMENT
DEFAULT_EXCHANGE = PREFIX + "_default_exchange"
DEFAULT_DEAD_LETTER_EXCHANGE = PREFIX + "_default_dead_letter_exchange"
SCHEMA = "app.application.utils.schemas.messaging.MESSAGE_PAYLOAD"
