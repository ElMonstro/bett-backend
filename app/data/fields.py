from django.db import models
from phonenumber_field import modelfields as phonenumber_fields

from app.application.utils import validators as custom_validators


class PhoneNumberField(phonenumber_fields.PhoneNumberField):
    """Higher level abstraction of phonenumber field."""


class JSONSchemaField(models.JSONField):
    """Extends JSONField and enforces a schema to be supplied."""

    def __init__(self, *args, **kwargs):
        self.schema = kwargs.pop("schema", None)
        if self.schema is None:
            msg = "All JSONFields require a schema for validation purposes."
            raise ValueError(msg)

        super().__init__(*args, **kwargs)

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        kwargs["schema"] = self.schema
        return name, path, args, kwargs

    def validate(self, value, model_instance):
        super().validate(value, model_instance)
        self._validate_schema(value)

    def _validate_schema(self, value):
        custom_validators.JsonSchemaValidator(self.schema).validate("field", value)
