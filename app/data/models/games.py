from django.db import models

from app.data.models.base import BaseModel
from app.data.models.provider import Provider


class Game(BaseModel):
    provider = models.ForeignKey(Provider, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
