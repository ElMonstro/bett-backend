import ulid


def get_ulid():
    """Generate a new ULID."""
    return str(ulid.new())
