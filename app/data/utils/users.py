from django.contrib.auth import get_user_model
from django.contrib.auth import models as auth_models

from app.data import choices


class RolesSetup:
    """Set up Roles."""

    Roles = choices.Roles

    def process(self):
        for role in self.Roles:
            auth_models.Group.objects.get_or_create(name=role.value)


class UserSetup:
    """User setup mixin."""

    @property
    def user_model(self):
        """User model."""
        return get_user_model()


class SystemUserSetup(UserSetup):
    """Set up System user."""

    phone = "+100000000003"

    def process(self):
        """Create system user."""
        self.user_model.objects.create_user(phone_number=self.phone)

    def get(self):
        "Get the system user"
        return self.user_model.objects.filter(phone_number=self.phone).get()


class APIUserSetup(UserSetup):
    """Set up API user."""

    def process(self):
        """Create system user."""
        siri = "initial-api-user"
        self.user_model.objects.create_api_user(
            phone_number="+100000000001",
            password=siri,
        )
