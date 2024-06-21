from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _


class BaseQuerySet(models.QuerySet):
    """Base queryset for all models not linked to a user."""

    def active(self):
        """Return all records marked as active."""
        return self.filter(active=True, deleted=False)

    def archived(self):
        """Return all records marked as non active."""
        return self.filter(active=False)

    def deleted(self):
        """Return all records marked as deleted."""
        return self.filter(deleted=True)

    def delete(self, *args, **kwargs):
        """Prevent deletion of the system generated data."""
        if self.filter(system_generated=True).exists():
            raise ValidationError(
                {
                    "system_generated": _(
                        "Forbidden! You cannot delete system generated data!",
                    ),
                },
            )

        super().delete(*args, **kwargs)


BaseManager = models.Manager.from_queryset(BaseQuerySet)
