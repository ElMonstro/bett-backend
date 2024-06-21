from django.core import exceptions as django_exceptions
from phonenumber_field import validators


def validate_phone_number(attribute: str, value: str):
    """Require phone number as international phone number format."""
    try:
        validators.validate_international_phonenumber(value=value)
    except django_exceptions.ValidationError as e:
        msg = f"The phone number entered is not valid. Got {value}"
        raise django_exceptions.ValidationError(
            {attribute: msg},
            code="invalid_phone_number",
        ) from e
