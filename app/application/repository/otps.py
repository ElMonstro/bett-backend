from app.application.repository.base import IRepository
from app.application.utils.loggers import AppLogger
from app.data.models import OTPToken

LOGGER = AppLogger(__name__)


class OTPTokenRepository(IRepository):
    """OTPTokenRepository serves as an abstraction layer for accessing and managing OTP
    data.

    This class utilizes the OTPToken model, facilitating CRUD operations for data
    interactions, ensuring that data access patterns are consistent and encapsulated
    within a single class.

    Attributes:
        model (model): A reference to OTPToken model.
    """

    model = OTPToken

    @classmethod
    def get_active(cls):
        """Retrieve a queryset containing active OTPToken instances."""
        return cls.queryset().active()

    @classmethod
    def get_user_active(cls, user, action):
        """Retrieve an active OTPToken instance for a user."""
        qs = cls.get_active().filter(user_id=user, action=action)
        return qs.get() if qs.exists() else None

    @classmethod
    def invalidate_token(cls, pk):
        """Mark OTPToken as stale/invalid."""
        cls.queryset().filter(id=pk).update(deleted=True, active=False)

    @classmethod
    def create(cls, **kwargs):
        """Create a new OTP Token with the given attributes."""
        _kwargs = kwargs
        _kwargs.setdefault("occurred_at", cls.now())
        return cls.model.objects.create(**_kwargs)

    @classmethod
    def get_or_create(cls, filter_kwargs: dict, default_kwargs: dict):
        """Create a new OTP Token with the given attributes."""
        user = filter_kwargs.get("user_id")
        if user is None:
            msg = "A user must be set in 'filter kwargs'. Got %s", filter_kwargs
            raise ValueError(msg)

        default_kwargs.setdefault("occurred_at", cls.now())
        default_kwargs.setdefault("created_by", user)
        default_kwargs.setdefault("updated_by", user)

        otp, created = cls.model.objects.get_or_create(
            **filter_kwargs,
            defaults=default_kwargs,
        )

        if created:
            msg = "Created a new token for %s", filter_kwargs
            LOGGER.info(msg)
        else:
            otp.updated_at = cls.now()
            otp.save(update_fields=["updated_at"])
            msg = "Using an existing token for %s", filter_kwargs
            LOGGER.info(msg)

        return otp
