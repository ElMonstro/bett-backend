from rest_framework import serializers

from app.interfaces.api.serializers.galaxsys.serializer import DataValidator


class AuthSerializer(DataValidator, serializers.Serializer):
    token = serializers.CharField(required=False)
    required_attrs = ["operator_id", "timestamp", "signature", "token"]

    def validate(self, attrs):
        self.missing_params_validator(attrs)
        self.validate_serializer_token(attrs["token"])
        self.validate_serializer_operator_id(attrs["operator_id"])
        self.signature_validator(
            operator_id=attrs["operator_id"],
            signature=attrs["signature"],
            timestamp=attrs["timestamp"],
        )

        return attrs
