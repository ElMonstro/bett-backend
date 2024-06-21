from django.utils import timezone


class IRepository:
    """IRepository serves as an abstraction layer for accessing and managing model
    data.

    This class  is the base class for all repositories, facilitating CRUD operations
    for data interactions, ensuring that data access patterns are consistent and
    encapsulated within a single class.

    Attributes:
        model (model): A reference to data model
    """

    model = None

    @classmethod
    def queryset(cls):
        """Retrieve a queryset containing all OTPToken instances."""
        return cls.model.objects.all()

    @classmethod
    def get_by_pk(cls, pk):
        """Retrive by a primary key."""
        return cls.queryset().filter(id=pk).get()

    @classmethod
    def now(cls):
        """Get current time."""
        return timezone.now()
