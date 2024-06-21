import secrets
import uuid
from functools import cached_property

from django.contrib.auth import hashers
from django.contrib.auth import models as auth_models
from django.core import exceptions as django_exceptions
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from app.data import choices
from app.data.utils.users import SystemUserSetup


class UserQuerySet(models.QuerySet):
    """Base queryset for User model."""

    def active(self):
        """Return all records marked as active."""
        return self.filter(is_active=True)

    def inactive(self):
        """Return all records marked as inactive."""
        return self.filter(is_active=False)

    def delete(self, *args, **kwargs):
        """Prevent deletion of the system generated data."""
        if self.filter(system_generated=True).exists():
            msg = _("Forbidden! You cannot delete system generated data!")
            raise django_exceptions.ValidationError(
                {"system_generated": msg},
                code="invalid_operation",
            )

        super().delete(*args, **kwargs)


_UserManager = models.Manager.from_queryset(UserQuerySet)


class UserManager(_UserManager):
    """Base manager for User models."""

    use_in_migrations = True

    def create_superuser(self, phone_number, password=None, **extra_fields):
        """Create a superuser."""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", choices.Roles.ADMINISTRATOR.value)

        if extra_fields.get("is_staff") is not True:
            msg = "Superuser must have is_staff=True."
            raise ValueError(msg)
        if extra_fields.get("is_superuser") is not True:
            msg = "Superuser must have is_superuser=True."
            raise ValueError(msg)

        return self._create_user(phone_number, password, **extra_fields)

    def create_user(self, phone_number, password=None, **extra_fields):
        """Create a normal user."""
        password = password or secrets.token_hex(32)

        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        extra_fields.setdefault("is_active", False)
        extra_fields.setdefault("role", choices.Roles.SYSTEM_USER.value)

        return self._create_user(phone_number, password, **extra_fields)

    def _create_user(self, phone_number, password, **extra_fields):
        """Create and save a user with the given phone number, and password."""
        extra_fields.setdefault("system_generated", True)
        extra_fields.setdefault("identifier", str(uuid.uuid4()))
        extra_fields.setdefault("occurred_at", timezone.now())

        if not phone_number:
            msg = "The given phone number must be set."
            raise ValueError(msg)

        role = extra_fields.pop("role", None)
        if not role:
            msg = "A role must be set for the user."
            raise ValueError(msg)
        user_role = self._get_role_by_name(role)

        user = self.model(phone_number=phone_number, **extra_fields)
        user.password = hashers.make_password(password)
        user.save(using=self._db)
        user.groups.add(user_role)
        return user

    def get_by_natural_key(self, username):
        """Retrieve a user instance based on the "natural key" of the user.

        A natural key is a field or set of fields that can be used to uniquely identify a record
        without needing to know the primary key (ID) of the record
        """
        return self.get(**{self.model.USERNAME_FIELD: username})

    def create_player(self, phone_number, password=None, **extra_fields):
        """Creates a user and sets the user as inactive."""
        extra_fields.setdefault("is_active", False)
        extra_fields.setdefault("role", choices.Roles.PLAYER.value)
        return self.create_user(phone_number, password, **extra_fields)

    def create_admin_user(self, phone_number, password=None, **extra_fields):
        """Creates a user and sets the user as inactive."""
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("role", choices.Roles.ADMINISTRATOR.value)
        return self.create_user(phone_number, password, **extra_fields)

    def create_api_user(self, phone_number, password=None, **extra_fields):
        """Creates a user and sets the user as inactive."""
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("role", choices.Roles.API_USER.value)
        return self.create_user(phone_number, password, **extra_fields)

    def _get_role_by_name(self, name):
        """Get a specific role by the name given."""
        role = auth_models.Group.objects.filter(name=name)
        if not role.exists():
            msg = f"A role with name '{name}' does not exist."
            raise django_exceptions.ValidationError({"role": msg}, code="invalid_role")
        return role.get()

    @cached_property
    def system_user(self):
        """Get the system user."""
        return SystemUserSetup().get()
