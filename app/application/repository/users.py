import secrets
import string

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from app.application.repository.base import IRepository
from app.application.utils.loggers import AppLogger
from app.data import choices
from app.data.models.wallet import UserWallet

LOGGER = AppLogger(__name__)


class UserRepository(IRepository):
    """UserRepository serves as an abstraction layer for accessing and managing user data.

    This class utilizes the user model, facilitating CRUD operations for user data
    interactions, ensuring that data access patterns are consistent and encapsulated
    within a single class.

    Attributes:
        User (model): A reference to Django's built-in User model or a custom user model
        if one is defined in the project settings.
    """

    model = get_user_model()
    PHONE_NUMBER_LENGTH = 13  # length of phone number

    @classmethod
    def generate_unique_name(cls, phone_number):
        """
        Generates a unique name for the given phone number.
        The phone number is masked and 'salted' with chars.
        please note that the algorithm for this is non-deterministic
        """
        name = ""
        if len(phone_number) >= cls.PHONE_NUMBER_LENGTH:  # check whether
            # phone number is of sufficient length
            masked_digits = "".join(secrets.choice(string.ascii_letters) for i in range(7))
            name = phone_number[:4] + masked_digits + phone_number[11:]
        return name

    @classmethod
    def all_players(cls):
        """Retrieve a queryset containing all user instances."""
        return cls.queryset().filter(groups__name=choices.Roles.PLAYER.value)

    @classmethod
    def get_active_players(cls):
        """Retrieve a queryset containing all active user instances."""
        return cls.all_players().active()

    @classmethod
    def get_pending_players(cls):
        """Retrieve a queryset containing all pending user instances."""
        return cls.all_players().inactive()

    @classmethod
    def create_player(cls, **kwargs):
        """Create a new pending user with the given attributes."""
        phone_number = kwargs.get("phone_number")
        name = cls.generate_unique_name(str(phone_number))
        kwargs["name"] = name
        user = cls.model.objects.create_player(**kwargs)
        try:
            with transaction.atomic():
                user_wallet = UserWallet.objects.create(
                    user=user,
                    occurred_at=timezone.now(),
                    created_by=user.id,
                    updated_by=user.id,
                )
                user_wallet.save()
        except Exception:
            err = "Error creating wallet for %s", user
            LOGGER.exception(err)
        return user

    @classmethod
    def get_user_by_phone_number(cls, phone_number):
        """Retrieve a user by a phone number."""
        return cls.queryset().filter(phone_number=phone_number).get()

    @classmethod
    def activate_user(cls, pk):
        """Mark user as active."""
        cls.queryset().filter(id=pk).update(is_active=True)

    @classmethod
    def get_user_by_id(cls, user_id):
        return cls.queryset().filter(id=user_id).first()

    @classmethod
    def get_user_by_identifier(cls, identifier):
        return cls.queryset().filter(identifier=identifier).first()

    @classmethod
    def update_user_password(cls, user, password):
        user.set_password(password)
        user.save()
