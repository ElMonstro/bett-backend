import base64
import os

import pyotp


class TimeOTP:
    """Generates a one-time password (OTP) using the Time-based One-Time Password
    (TOTP) algorithm."""

    @classmethod
    def generate(cls):
        """Generate Time-based One-Time Password

        Returns:
            int: The generated OTP.
        """
        totp = pyotp.TOTP(base64.b32encode(os.urandom(16)).decode("utf-8"))
        return totp.now()
