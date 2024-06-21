from django.db import models

from app.data.models.base import BaseModel


class ApiKey(BaseModel):
    """
    API key to be used for the server to server communication with stp.
    Will be included in the header of each request as x-stp-api-key


    Fields:
        identifier: the key itself as a string (this field is inherited
         from Identifiable)
        name: name of the client for whom the key is associated with
        active: Boolean field to enable revoking without deleting the key
         (this field is inherited from Archivable)
        description: a description of the api key

    """

    name = models.CharField(max_length=200)
    description = models.TextField()
