import logging
from abc import ABCMeta
from abc import abstractmethod

from django.contrib.auth import get_user_model
from django.core.exceptions import FieldError
from django.core.exceptions import ValidationError

from app.application.utils.lazy_import import LazyImport
from app.data.choices.currencies import Currency
from app.data.models import AccountEntry
from app.data.models import Transaction

LOGGER = logging.getLogger(__name__)
User = get_user_model()

source_types_map = {
    "transfer": {
        "document": LazyImport("app.data.models.transfers.Transfer"),
    },
}


class PostingRuleInterface(metaclass=ABCMeta):
    """Interface for posting rules."""

    def __init__(self):
        """Constructor for a posting rule.

        This is the entry point for a posting rule.
        """
        self.setup()

    @abstractmethod
    def setup(self):
        """Setup the posting rule."""

    @abstractmethod
    def process(self, event):
        """Process an event into accounting entries.

        Args:
            event (Event): The event to process.
        """


class PostingRuleBase(PostingRuleInterface):
    """Base class for accounting entries posting rules."""

    def setup(self):
        """Set up a posting rule."""
        self._user = None
        self.errors = []

    def fetch_object(self, model, err_msg=None, **kwargs):
        """Fetch an object from the database.

        Args:
            model (Model): The model to fetch.
            err_msg (str): The error message to log.
            **kwargs: The keyword arguments to use to fetch the object."""
        instance = None

        try:
            instance = model.objects.get(**kwargs)
        except (model.DoesNotExist, FieldError):
            msg = f"Record of type {model.__name__} with parameters {kwargs} does not exist."
            msg = err_msg or msg
            LOGGER.exception(msg)
            self.errors.append(msg)
        return instance

    def blow_up_if_errors(self, errors=None):
        """Raise a validation error if there are any errors."""
        errors = errors or self.errors
        if errors:
            raise ValidationError({"__all__": errors})

    def user(self):
        """Return the user to use for this posting rule."""
        if self._user:
            return self._user
        self._user = self.source().user
        return self._user

    def source(self, source, source_type, source_map=source_types_map):
        """Fetch the source document for this posting rule."""
        model = source_map[source_type]["document"].get()
        return self.fetch_object(model, pk=source)

    def source_and_user(self, event):
        """Return the source document and user as a pair."""
        source_id = event.data["document_id"]
        source_type = event.data["source_type"]

        user = self.user(event)
        source_document = self.source(source_id, source_type)
        return source_document, user


class UnknownEventPostingRule(PostingRuleBase):
    """The fallback rule for when an event doesn't have posting rules."""

    def process(self, event):
        """Process into the black hole by simply logging."""
        msg = (
            "An unknown event was received. "
            "It has no posting rules configured to process it."
            f"Event payload: {event.data}",
        )
        LOGGER.error(msg)


class PostingRuleAccountingBase(PostingRuleBase):
    """Base class for posting rules that generate accounting entries."""

    def default_currency(self):
        """Obtain the default currency.

        Currently only doing Kenya Shillings.
        """
        return Currency.ETB.value

    def accounting_entry_defaults(self, event, currency=None):
        """Generate default account entry details."""
        source, user = self.source_and_user(event)
        return {
            "currency": currency or self.default_currency(),
            "occurred_at": event.data["occurred_at"],
            "user": user,
            "created_by": source.updated_by,
            "updated_by": source.updated_by,
        }

    def transaction(  # noqa: PLR0913
        self,
        dr_values,
        cr_values,
        defaults,
        source,
        user,
        desc,
        transacted_at,
        amount,
    ):
        """Create a transaction with the indicated debit and credit values."""
        dr_values.update(defaults)
        cr_values.update(defaults)

        dr_entry = AccountEntry(**dr_values)
        cr_entry = AccountEntry(**cr_values)

        return Transaction(
            created_by=source.updated_by,
            cr_entry=cr_entry,
            dr_entry=dr_entry,
            description=desc,
            user=user,
            source_document=source,
            source_document_type=source.document_type,
            updated_by=source.updated_by,
            transacted_at=transacted_at,
            amount=amount,
        )
