from datetime import timedelta, datetime

from rest_framework import serializers

from app.application.repository import RoundsRepository
from app.application.repository.galaxsys.galaxsys_items_repository import GalaxsysItemsRepository
from app.application.utils.loggers import AppLogger
from app.data import choices
from django.db import transaction
from app.data.choices.gal import BET_OPERATION_TYPES
import app.interfaces.api.serializers.galaxsys.serializer as galaxsys_serializers
from app.data.models.galaxsys import GalaxsysRound

LOGGER = AppLogger(__name__)


class BetItemSerializer(
    galaxsys_serializers.DataValidator,
    serializers.Serializer,
    galaxsys_serializers.UserBalanceInRequest,
):
    player_id = serializers.CharField(required=False)
    token = serializers.CharField(required=False)
    game_id = serializers.IntegerField(required=False)
    round_id = serializers.CharField(required=False, allow_null=True)
    tx_id = serializers.CharField(required=False)
    operation_type = serializers.IntegerField(required=False)
    currency_id = serializers.CharField(required=False)
    bet_amount = serializers.DecimalField(max_digits=20, decimal_places=6, required=False)
    change_balance = serializers.BooleanField(required=False)
    ignore_expiry = serializers.BooleanField(required=False, default=False)
    bonus_ticket_id = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    info = serializers.CharField(required=False, allow_blank=True)
    metadata = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    is_combine_rounds = serializers.BooleanField(required=False, default=False, allow_null=True)

    required_attrs = [
        "currency_id",
        "token",
        "player_id",
        "game_id",
        "round_id",
        "tx_id",
        "operation_type",
        "bet_amount",
        "change_balance",
        "ignore_expiry",
        "info",
    ]

    def set_player_from_id(self, player_id):
        self.user = player_id

    def validate_serializer_operation_type(self, operation_type, change_balance):
        if BET_OPERATION_TYPES.get(str(operation_type)) is None:
            raise galaxsys_serializers.CustomGalaxsysException(
                detail="Incorrect Operation Type",
                error_code=1,
                items=[
                    {
                        "externalTxId": "",
                        "balance": self.player_balance,
                        "info": 11,
                        "errorCode": 19,
                        "metadata": "",
                    }
                ],
            )
        if operation_type == 1 and not change_balance:
            raise galaxsys_serializers.CustomGalaxsysException(
                detail="Incorrect Operation Type",
                error_code=1,
                items=[
                    {
                        "externalTxId": "",
                        "balance": self.player_balance,
                        "info": 11,
                        "errorCode": 19,
                        "metadata": "",
                    }
                ],
            )

    def validate_player_from_token(self, token, player_id):
        if self.context["token_users"].get(token):
            if str(self.context["token_users"][token].id) != player_id:
                raise galaxsys_serializers.CustomGalaxsysException(
                    detail="Wrong Player Id",
                    error_code=4,
                    items=[
                        {
                            "externalTxId": "",
                            "balance": 0.0,
                            "info": 11,
                            "errorCode": 4,
                            "metadata": "",
                        }
                    ],
                )

    def set_player_from_token_or_player_id(self, token, player_id):
        if token:
            self.validate_player_from_token(token, player_id)
            self.set_player_from_token(token)
        else:
            self.set_player_from_id(player_id)

    def validate(self, attrs):
        self.missing_params_validator(attrs)
        self.set_player_from_id(attrs["player_id"])
        self.validate_serializer_token(attrs["token"], ignore_expiry=attrs["ignore_expiry"])
        self.currency_validator(attrs["currency_id"], "KES")
        self.validate_serializer_operation_type(attrs["operation_type"], attrs["change_balance"])

        return attrs

    def to_internal_value(self, attrs):
        return super().to_internal_value(attrs)


class BetTransactionSerializer(galaxsys_serializers.DataValidator, serializers.Serializer):
    all_or_none = serializers.BooleanField(required=False, default=False)
    provider_id = serializers.IntegerField(required=False)
    items = BetItemSerializer(many=True, required=False)

    required_attrs = [
        "operator_id",
        "timestamp",
        "signature",
        "items",
        "all_or_none",
        "provider_id",
    ]

    def set_user_from_item(self, item):
        try:
            self.user = item.get("player_id")
        except Exception as e:
            LOGGER.exception(f"Error setting user from item: {e}")
            try:
                self.token = item.get("token")
            except Exception as e:
                LOGGER.exception(f"Error setting token from item: {e}")

    def validate(self, attrs):
        self.missing_params_validator(attrs)
        self.set_user_from_item(attrs["items"][0])
        self.validate_serializer_operator_id(attrs["operator_id"])
        self.signature_validator(
            operator_id=attrs["operator_id"],
            signature=attrs["signature"],
            timestamp=attrs["timestamp"],
        )
        return attrs

    def process(self, response):
        for item in self.validated_data["items"]:
            try:
                self.token = item.get("token")
                round_id = item.get("round_id")
                ignore_expiry = item.get("ignore_expiry")
                if not ignore_expiry:
                    try:
                        self.token.check_exp()
                        self.token.set_exp(
                            from_time=datetime.now(), lifetime=timedelta(minutes=30)
                        )
                    except Exception as e:
                        response.append(
                            {
                                "externalTxId": "",
                                "balance": self.player_balance,
                                "info": 11,
                                "errorCode": 3,
                                "metadata": "",
                            }
                        )
                        continue

                game_id = self.validate_bet_game_id(item=item, response=response)
                if not game_id:
                    continue
                round_exists = GalaxsysItemsRepository.get_round_by_id(round_id)
                if round_exists:
                    if round_exists.reverted:
                        response.append(
                            {
                                "externalTxId": "",
                                "balance": self.player_balance,
                                "metadata": "",
                                "info": item["info"],
                                "errorCode": 14,
                            }
                        )
                        continue
                else:
                    galaxsys_round = GalaxsysRound.objects.create(
                        round_id=round_id, player_id=self.user.id
                    )
                bet_exists = GalaxsysItemsRepository.get_item_if_exists(item["tx_id"])
                if bet_exists:
                    response.append(
                        {
                            "externalTxId": bet_exists.tx_id,
                            "balance": self.player_balance,
                            "metadata": "",
                            "info": item["info"],
                            "errorCode": 8,
                        }
                    )
                else:
                    GalaxsysItemsRepository.save_bet_to_db(
                        item=item, response=response, user=self.user
                    )
            except Exception as e:
                msg = f"Error processing bet transaction: {e}"
                LOGGER.exception(msg)
                match str(e):
                    case "Insufficient funds":
                        response.append(
                            {
                                "externalTxId": "",
                                "balance": self.player_balance,
                                "metadata": "",
                                "info": item["info"],
                                "errorCode": 6,
                            }
                        )
                    case _:
                        response.append(
                            {
                                "externalTxId": "",
                                "balance": self.player_balance,
                                "metadata": "",
                                "info": item["info"],
                                "errorCode": 999,
                            }
                        )
