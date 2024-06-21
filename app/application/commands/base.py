import datetime

import attrs
from django.utils import timezone


@attrs.frozen
class ICommand:
    """The command interface."""

    occurred_at: datetime.datetime = attrs.field(default=attrs.Factory(timezone.now))

    def process(self):
        """Subclasses must implement this method."""
        msg = "Subclasses must implement this method."
        raise NotImplementedError(msg)

    @property
    def extra_kwargs(self):
        """Return extra kwargs that must be present in the command."""
        return {
            "occurred_at": self.occurred_at,
        }
