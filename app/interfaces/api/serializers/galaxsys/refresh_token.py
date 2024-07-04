from datetime import datetime, timedelta
from rest_framework import serializers
from rest_framework.fields import empty

from app.application.repository import UserRepository
from app.application.utils.tokens import GameToken
from app.interfaces.api.serializers.galaxsys.serializer import DataValidator, CustomGalaxsysException


class RefreshTokenSerializer(DataValidator, serializers.Serializer):
    token = serializers.CharField(required=False)
    change_token = serializers.BooleanField(required=False)
    token_life_time = serializers.IntegerField(required=False)

    required_attrs = [
        "operator_id",
        "timestamp",
        "signature",
        "token",
        "token_life_time",
        "change_token",
    ]

    def validate(self, attrs):
        self.missing_params_validator(attrs)
        self.validate_serializer_operator_id(attrs["operator_id"])
        self.signature_validator(
            operator_id=attrs["operator_id"],
            signature=attrs["signature"],
            timestamp=attrs["timestamp"],
        )
        self.validate_serializer_token(attrs["token"])
        return attrs

    def process(self, attrs):
        change_token = attrs.get("change_token")
        token_life_time = attrs.get("token_life_time")
        try:
            token = GameToken(attrs.get("token"))
            if change_token:
                token = self.reissue_token(attrs)
            if change_token is False:
                self.refresh_token(token, token_life_time)
            return token
        except Exception as e:
            raise CustomGalaxsysException(
                detail="Session not found", error_code=2
            )

    def expire_token(self, token):
        try:
            token.set_exp(from_time=datetime.now(), lifetime=timedelta(seconds=0))
        except Exception:
            raise CustomGalaxsysException(
                detail="Session not found", error_code=2
            )

    def reissue_token(self, attrs):
        sent_token = attrs.get("token")
        try:
            token = GameToken(sent_token, verify=False)
            user_id = token.get("user_id")
            user = UserRepository.get_user_by_id(user_id)
            self.expire_token(token)
            if not user:
                raise ValueError("User not found")
            new_token = GameToken.for_user(user)
            return new_token
        except Exception as e:
            raise CustomGalaxsysException(
                detail="Session not found", error_code=2
            )

    def refresh_token(self, token, lifetime):
        try:
            token.set_exp(from_time=datetime.now(), lifetime=timedelta(seconds=lifetime))
        except Exception:
            raise CustomGalaxsysException(
                detail="Session not found", error_code=2
            )
