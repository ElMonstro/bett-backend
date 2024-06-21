# ruff: noqa: SLF001

import json

from django.db import models
from django.db.utils import DEFAULT_DB_ALIAS

from app.application.utils.lazy_import import LazyImport
from app.application.utils.validators.jsonschema import JsonSchemaValidator
from app.checks.utils import check_extension_exists


class JsonSchemaConstraint(models.BaseConstraint):
    violation_error_code = "invalid_json"
    violation_error_message = "Provided Json Value Does Not Conform to the required schema `{}`"

    def __init__(  # noqa: PLR0913
        self,
        *,
        schema,
        field,
        name,
        violation_error_code=None,
        violation_error_message=None,
    ):
        self.field = field
        self.name = name
        self.schema = schema
        super().__init__(
            name=name,
            violation_error_code=self.violation_error_code,
            violation_error_message=self.violation_error_message.format(self.schema),
        )

    def deconstruct(self):
        path, args, kwargs = super().deconstruct()
        kwargs["schema"] = self.schema
        kwargs["field"] = self.field
        return path, args, kwargs

    @property
    def _schema(self):
        _schema = LazyImport(self.schema).get()
        return json.dumps(_schema)

    def _get_check_sql(self, model, schema_editor):
        if not check_extension_exists(extension="plpgsql"):
            self._create_extension(schema_editor, extension="plpgsql")

        field = model._meta.get_field(self.field)
        return f"validate_json_schema('{self._schema}', {field.column})"

    def _create_extension(self, schema_editor, extension):
        schema_editor.execute(
            f"CREATE EXTENSION IF NOT EXISTS {schema_editor.quote_name(extension)}",
        )

    def constraint_sql(self, model, schema_editor):
        check = self._get_check_sql(model, schema_editor)
        return schema_editor._check_sql(self.name, check)

    def create_sql(self, model, schema_editor):
        check = self._get_check_sql(model, schema_editor)
        return schema_editor._create_check_sql(model, self.name, check)

    def remove_sql(self, model, schema_editor):
        return schema_editor._delete_check_sql(model, self.name)

    def validate(self, model, instance, exclude=None, using=DEFAULT_DB_ALIAS):
        field = model._meta.get_field(self.field)
        field_value = getattr(instance, field)
        JsonSchemaValidator(self._schema).validate(self.field, field_value)
