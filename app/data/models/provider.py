from django.db import models

from app.data.models.base import BaseModel


class Provider(BaseModel):
    """
    Represents a provider of a game. e.g. spribe, pragmatic play, etc
    """

    name = models.CharField(max_length=100)
