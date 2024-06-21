from drf_spectacular.utils import inline_serializer
from rest_framework import serializers
from rest_framework import status

token_ok = {
    status.HTTP_200_OK: inline_serializer(
        name="GameToken",
        fields={
            "token": serializers.CharField(default=True),
            "user_id": serializers.UUIDField(default=True),
        },
    ),
}
