from django.contrib.auth import models as auth_models
from django.db import models
from django.utils.functional import cached_property
from django.utils.translation import gettext_lazy as _

from app.data import choices
from app.data import fields as custom_fields
from app.data.managers.users import UserManager
from app.data.models import base


class User(
    base.Identifiable,
    auth_models.AbstractBaseUser,
    auth_models.PermissionsMixin,
):
    """Custom user model extending Django's AbstractBaseUser and PermissionsMixin, tailored for
    applications where phone number is a primary user identifier. This model uniquely identifies
    users by their phone numbers and automatically generates usernames based on those numbers.

    Fields:
        phone_number: A unique field to store the user's phone number.
        username: A system-generated field that mirrors the phone number, ensuring each user has a
            unique identifier besides their phone number. This field persists in the database
            for efficiency and compliance with Django's user model requirements.
        name: An optional field for the user's name, allowing for a blank entry.
        is_staff: A boolean indicating whether the user can access the admin site.
        is_active: A boolean flag indicating if the user's account is considered active.
        system_generated: A boolean indicating whether the user was created by automated processes
            rather than direct signup.

    The model uses a custom queryset (`UserManager`) to implement additional user-specific
    query functionality.

    Meta:
    - The model defines a unique constraint on the `phone_number` field to ensure that each user
      can be uniquely identified by their phone number.
    - Verbose names are provided for better representation within the Django admin interface.
    """

    phone_number = custom_fields.PhoneNumberField(max_length=64, unique=True)
    username = models.GeneratedField(
        expression=models.F("phone_number"),
        output_field=models.CharField(),
        db_persist=True,
        unique=True,
    )
    name = models.CharField(_("name"), max_length=254, blank=True)
    is_staff = models.BooleanField(_("staff status"), default=False)
    is_active = models.BooleanField(_("active"), default=True)
    system_generated = models.BooleanField(_("system generated"), default=False)
    currency = models.CharField(
        _("currency"),
        choices=choices.Currencies.choices,
        default=choices.Currencies.KES,
    )

    objects = UserManager()

    USERNAME_FIELD = "phone_number"
    EMAIL_FIELD = None
    REQUIRED_FIELDS = ["password"]

    class Meta(base.Identifiable.Meta):
        verbose_name = _("user")
        verbose_name_plural = _("users")
        constraints = [
            models.UniqueConstraint(
                fields=["phone_number"],
                name="unique_phone_number_per_user",
            ),
        ]

    def __str__(self):
        """Get the string representation of the User model."""
        return self.phone_number.as_e164

    @cached_property
    def has_api_access(self):
        """Check that the user has access to API."""
        required_groups = [
            choices.Roles.API_USER.value,
            choices.Roles.ADMINISTRATOR.value,
        ]
        return self.groups.filter(name__in=required_groups).exists()
