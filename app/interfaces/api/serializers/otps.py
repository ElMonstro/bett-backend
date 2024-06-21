from rest_framework import serializers

from app.application import repository
from app.interfaces.api.serializers import users as user_serializers


class OTPTokens(serializers.ModelSerializer):
    """Serializer used when listing all OTP tokens."""

    user = user_serializers.User(read_only=True)

    class Meta:
        model = repository.OTPTokenRepository.model
        fields = ["id", "user", "code", "action"]
