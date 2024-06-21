from rest_framework import viewsets

from app.application.repository import OTPTokenRepository
from app.interfaces.api.serializers import otps as otp_serializers


class OTPToken(viewsets.ReadOnlyModelViewSet):
    """List all OTP tokens."""

    serializer_class = otp_serializers.OTPTokens
    http_method_names = ["get"]
    queryset = OTPTokenRepository.get_active()
