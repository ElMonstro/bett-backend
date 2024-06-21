from django.db import models
from django.utils.translation import gettext_lazy as _


class TransitionStatus(models.TextChoices):
    """Choices for transitions source types.

    Choices:
        DRAFT: Draft status
        IN_PROGRESS: In progress status
        COMPLETE: Completed status
        FAILED: Failed status
    """

    DRAFT = "DRAFT", _("Draft")
    IN_PROGRESS = "IN_PROGRESS", _("In progress")
    COMPLETE = "COMPLETE", _("Complete")
    FAILED = "FAILED", _("Failed")
