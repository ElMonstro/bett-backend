import attrs

from app.application import repository
from app.application.commands.base import ICommand


@attrs.frozen(kw_only=True)
class CreatePostingRuleEventLog(ICommand):
    """Command issued to create a posting rule event log.

    Attrs:
        payload: dict: The payload of the posting rule event.
    """

    payload: dict = attrs.field()

    def process(self):
        """Process the command."""
        extra_kwargs = self.extra_kwargs
        return repository.PostingRuleEventLogRepository.create(
            payload=self.payload,
            **extra_kwargs,
        )
