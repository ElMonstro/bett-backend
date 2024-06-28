import hashlib
import hmac

from django.conf import settings


class Signature:
    KEY = settings.GALAXSYS_SECRET_KEY.encode("ascii")

    @classmethod
    def generate_signature(cls, operator_id, timestamp):
        """
        Generate HMACSHA256 signature for a given message and
         the predefined constant secret key.
        """
        if not operator_id:
            operator_id = settings.GALAXSYS_OPERATOR_ID
        message = f"{timestamp}{operator_id}"
        message = message.encode("ascii")
        hashed = hmac.new(cls.KEY, message, hashlib.sha256).digest()
        return "".join(f"{byte:02x}" for byte in hashed)
