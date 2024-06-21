from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from app.data import choices
from app.data.models.base import AbstractBase


class OTPToken(AbstractBase):
    """Represents tokens associated with a user.

    Meta:
    - The model defines a unique constraint on the `user` and `active` field
     to ensure that each user can only have one active otp at a time.
    """

    code = models.CharField(_("verification code"), max_length=255)
    action = models.CharField(_("action"), max_length=100, choices=choices.Tokens)

    class Meta(AbstractBase.Meta):
        verbose_name = _("otp token")
        verbose_name_plural = _("otp tokens")
        constraints = [
            models.UniqueConstraint(
                fields=["user", "action"],
                condition=models.Q(active=True),
                name="one_active_otp_per_user",
            ),
        ]

    def __str__(self):
        """Get the string representation of the OTPToken model."""
        return f"{self.code}"

    @property
    def valid_otp(self) -> bool:
        """Check if otp is valid based on lifespan specified in settings."""
        lifespan_in_seconds = float(settings.OTP_EXPIRE_TIME * 60)
        now = timezone.now()
        time_diff = now - self.updated_at
        time_diff = time_diff.total_seconds()
        return time_diff < lifespan_in_seconds
