import base64
import hashlib
import hmac


class ToKenSignature:
    def generate_signature(self, message, secret_key):
        """
        Generate HMACSHA256 signature for a given message and secret key.
        """
        key = secret_key.encode("utf-8")
        message = message.encode("utf-8")
        hashed = hmac.new(key, message, hashlib.sha256)
        return base64.b64encode(hashed.digest()).decode("utf-8")
