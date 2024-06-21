from django.core.exceptions import ValidationError
from django.db import transaction

from app.data.utils.transitions.utils import is_valid_transition


class BaseMixin:
    _transition_field = None
    _transition_graph = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Check field to be logged
        assert self._transition_field, "Transition field has not been set"
        assert self._transition_field in [
            f.name for f in self._meta.fields
        ], f"Target object has no attribute {self._transition_field}"

        self._old_transition_value = (
            getattr(self, self._transition_field)
            if hasattr(self, self._transition_field)
            else None
        )

    def get_transition_graph(self):
        """This method allows for returning of a custom transition graph."""
        return self._transition_graph

    def can_transition_to(self, _from, _to):
        transition_graph = self.get_transition_graph()
        return is_valid_transition(transition_graph, _from, _to)


class TransitionMixin(BaseMixin):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        assert self._transition_graph or self.get_transition_graph(), (
            "Transition graph has not been specified. Assign class attribute"
            "_transition_graph or define method get_transition_graph."
        )

    def pre_transition(self, data, transition_from, transition_to):
        """Override this method to add functionality to precede a transition.

        Args:
        :param data dict Data passed on to the transition method for
            processing
        :param transition_from (string) Previous workflow state
        :param transition_to string Next workflow state
        """

    def process_transition(self, data, transition_from, transition_to):
        """Override this method to implement the cascading effect of a transition.

        Args:
        :param data dict Read only dict data structure containing data posted.
        :param transition_from (string) Previous workflow state
        :param transition_to string Next workflow state
        """

    def post_transition(self, data, transition_from, transition_to):
        """Override this method to add functionality to follow a transition.

        Args:
        :param data dict Data passed on to the transition method for further
            processing
        :param transition_from (string) Previous workflow state
        :param transition_to string Next workflow state
        """

    @transaction.atomic
    def transition(self, data):
        """Model instance method responsible for handling transitions."""
        _from = self._old_transition_value
        _to = getattr(self, self._transition_field)

        if self.can_transition_to(_from, _to):
            self.pre_transition(data, _from, _to)
            self.process_transition(data, _from, _to)
            self.save()
            self._old_transition_value = _to
            self.post_transition(data, _from, _to)
        else:
            error = {
                self._transition_field: f"{_from} to {_to} is an invalid transition.",
            }
            raise ValidationError(error)
        return self
