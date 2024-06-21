import attrs

from app.application import repository
from app.application.commands.base import ICommand
from app.application.utils import validators


@attrs.frozen(kw_only=True)
class CreateUser(ICommand):
    """Command issued to create a user.

    Attrs:
        phone_number: The phone number of the user.
        password: The password of the user.
    """

    phone_number: str = attrs.field()
    password: str = attrs.field()

    @phone_number.validator
    def validate_phone_number(self, attribute, value):
        """Validate phone number."""
        validators.validate_phone_number(attribute=attribute, value=value)

    def process(self):
        """Process the command."""
        extra_kwargs = self.extra_kwargs
        return repository.UserRepository.create_player(
            phone_number=self.phone_number,
            password=self.password,
            **extra_kwargs,
        )
