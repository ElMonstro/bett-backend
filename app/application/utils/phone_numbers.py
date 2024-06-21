import phonenumbers


def prefix_plus_to_double_zero(phone_number):
    """Converts an internationally formatted phone number with a '+' prefix to a
    format with '00' prefix.

    Args:
        phone_number (str|PhoneNumber): The phone number to be formatted in es654 format.

    Returns:
        str: The formatted phone number starting with '00' instead of '+'.
    """
    _phone_number = (
        phone_number.as_e164
        if isinstance(phone_number, phonenumbers.PhoneNumber)
        else phone_number
    )
    parsed_number = phonenumbers.parse(_phone_number)
    country_code = parsed_number.country_code
    national_number = parsed_number.national_number
    return f"00{country_code}{national_number}"
