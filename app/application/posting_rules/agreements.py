from collections import defaultdict

from django.conf import settings

from app.application.utils.lazy_import import LazyImport


class Agreement:
    """Agreement event class."""

    def __init__(self):
        """Initialize an agreement event."""
        self.posting_rules = defaultdict(set)
        for key, value in settings.POSTING_RULES.items():
            for rule in value:
                self.posting_rules[key].add(LazyImport(rule).get())

        self.fallback_rule = self.posting_rules.get("unknown", [])

    def get_posting_rules(self, event: str):
        """Get posting rules for an event.

        Args:
            event (str): Event name.

        Returns:
            list: List of posting rules.
        """
        return self.posting_rules.get(event, self.fallback_rule)


DEFAULT_AGREEMENT = Agreement()
