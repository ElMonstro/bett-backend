import jsonschema
from django.core.exceptions import ValidationError

from app.application.utils.lazy_import import LazyImport


class JsonSchemaValidator:
    """Require that a json object or dictionary conforms to a specified schema."""

    def __init__(self, schema) -> None:
        """Initialize the json schema validator."""
        self._schema = LazyImport(schema)

    @property
    def schema(self):
        """Initialize the schema."""
        return jsonschema.Draft202012Validator(
            schema=self._schema.get(),
            format_checker=jsonschema.Draft202012Validator.FORMAT_CHECKER,
        )

    def validate(self, value_name, value):
        """Require that value conforms to specified schema format.

        :raises: ValidationError
        """
        if not self.schema.is_valid(instance=value):
            errors = [
                error.message for error in sorted(self.schema.iter_errors(instance=value), key=str)
            ]
            msg = (
                f"{value_name} does not conform to the expected format according to the ",
                f"{self.schema} schema Received {value!r}. JsonSchema Errors: {errors!r}",
            )
            self.blow_up_errors(msg)

    def blow_up_errors(self, error_message):
        """Raise a validation error with specified message."""
        raise ValidationError(
            message=error_message,
            code="invalid",
        )
