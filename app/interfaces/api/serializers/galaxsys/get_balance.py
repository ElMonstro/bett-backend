from django.conf import settings
from rest_framework import serializers
import app
from app.application.utils.tokens import GameToken
from app.interfaces.api.serializers.galaxsys.serializer import DataValidator, CustomGalaxsysException


class GetBalanceSerializer(DataValidator, serializers.Serializer):
    token = serializers.CharField(required=False)
    player_id = serializers.CharField(required=False)
    currency_id = serializers.CharField(required=False)
    required_attrs = ["operator_id", "timestamp", "signature", "token", "player_id", "currency_id"]

    def signature_validator(self, operator_id, signature, timestamp):
        generated_signature = app.interfaces.api.serializers.galaxsys.Signature.generate_signature(operator_id,
                                                                                                   timestamp)
        if generated_signature != signature:
            raise CustomGalaxsysException(
                detail="Invalid Signature", error_code=12, extras={
                    "balance": 0.0,
                    "currencyId": "KES"
                }
            )

    def currency_validator(self, currency_id, user_currency_id):
        if currency_id != user_currency_id:
            raise CustomGalaxsysException(
                detail="Wrong Currency Id", error_code=16, extras={
                    "balance": 0.0,
                    "currencyId": "KES"
                }
            )
        return True

    def validate_serializer_operator_id(self, operator_id):
        if operator_id != settings.GALAXSYS_OPERATOR_ID:
            raise CustomGalaxsysException(
                detail="Wrong Operator id", error_code=15, extras={
                    "balance": 0.0,
                    "currencyId": "KES"
                }
            )
        return True

    def validate_serializer_token(self, token, ignore_expiry=False):
        try:
            token = GameToken(token, verify=False)
            self.token = str(token)
        except Exception as e:
            raise CustomGalaxsysException(
                detail=f"Session not found", error_code=2,
                extras={
                    "balance": 0.0,
                    "currencyId": "KES"
                }
            ) from None
        if ignore_expiry:
            return True
        try:
            token.check_exp()
        except Exception as e:
            raise CustomGalaxsysException(
                detail=f"Session expired", error_code=3,
                extras={
                    "balance": 0.0,
                    "currencyId": "KES"
                }
            ) from None
        return True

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

    def process(self):
        ...
