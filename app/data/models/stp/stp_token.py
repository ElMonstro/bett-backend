import secrets
import uuid
from datetime import timedelta

from django.db import models
from django.utils import timezone

from app.data.models import User


class STPToken(models.Model):
    """
    STP Token Model represents a transient url-safe token passed
     to stp on every
    request as a url param.
    Fields:
    token (str): The token value as a string
    user_uuid: uuid foreign key to the users table
    expiry: dateTimeField representing the expiration time of the token.
     It is auto set to 2hours from creation time.
    """

    id = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
        primary_key=True,
    )
    identifier = models.UUIDField(editable=False, unique=True, default=uuid.uuid4)
    token = models.CharField(max_length=255, unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    expiry = models.DateTimeField()

    def __str__(self):
        return self.token

    @classmethod
    def create_token_for_user(cls, user_id):
        # generate token using secrets.url_safe() method
        token = secrets.token_urlsafe(32)
        # create STPToken object
        user = User.objects.get(pk=user_id)
        expiry_time = timezone.now() + timedelta(hours=2)
        return cls.objects.create(
            token=token,
            user=user,
            expiry=expiry_time,
        )
