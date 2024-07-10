from datetime import datetime, timedelta
from django.conf import settings
from rest_framework import serializers
from rest_framework.fields import empty

import app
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

    def validate_serializer_operator_id(self, operator_id):
        if operator_id != settings.GALAXSYS_OPERATOR_ID:
            raise CustomGalaxsysException(
                detail="Wrong Operator id", error_code=15
            )

    def signature_validator(self, operator_id, signature, timestamp):
        generated_signature = app.interfaces.api.serializers.galaxsys.Signature.generate_signature(operator_id,
                                                                                                   timestamp)
        if generated_signature != signature:
            raise CustomGalaxsysException(
                detail="Invalid Signature", error_code=12
            )

    def validate_serializer_token(self, token, ignore_expiry=False):
        try:
            token = GameToken(token, verify=False)
            self.token = str(token)
        except Exception as e:
            raise CustomGalaxsysException(
                detail=f"Session not found", error_code=2
            ) from None
        if ignore_expiry:
            return True
        try:
            token.check_exp()
        except Exception as e:
            raise CustomGalaxsysException(
                detail=f"Session expired", error_code=3
            ) from None
        return True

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
                detail="Session not found", error_code=2, items=None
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
