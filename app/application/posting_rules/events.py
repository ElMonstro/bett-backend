import json

from django.db import transaction

from app.application import commands
from app.application.posting_rules.agreements import DEFAULT_AGREEMENT
from app.application.utils.json_encoder import CustomJSONEncoder


class Event:
    """An event is a data structure that represents an event that has occurred in the system.

    Args:
        data (dict): The data associated with the event.
        user (User): The user that triggered the event.
        agreement (Agreement): The agreement that the event is associated with.
    """

    def __init__(self, data, agreement=None) -> None:
        """Initializes the event."""
        assert isinstance(data, dict), "Data to an event must be a dictionary."
        assert "event_type" in data, "Event must have an event_type."
        self.agreement = agreement or DEFAULT_AGREEMENT
        self.data = data
        self.data["is_processed"] = False

    @property
    def event_type(self):
        """Returns the event type."""
        return self.data["event_type"]

    @property
    def is_processed(self):
        """Returns whether the event has been processed."""
        return self.data["is_processed"]

    @property
    def posting_rules(self):
        """Returns the posting rules associated with the event."""
        return self.agreement.get_posting_rules(self.event_type)

    @transaction.atomic
    def process(self):
        """Processes the event."""
        for rule in self.posting_rules:
            rule().process(self)
        self.data["is_processed"] = True
        self.log()

    def log(self):
        """Logs the event."""
        data = self.data.copy()
        log_data = json.dumps(data, cls=CustomJSONEncoder)
        payload = {
            "event_type": self.event_type,
            "data": log_data,
            "is_processed": self.is_processed,
            "created_by": self.user,
            "updated_by": self.user,
        }
        log = commands.CreatePostingRuleEventLog(payload=payload)
        return log.process()
