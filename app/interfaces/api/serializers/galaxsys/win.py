from rest_framework import serializers

from app.application.repository.galaxsys.galaxsys_items_repository import GalaxsysItemsRepository
from app.application.utils.loggers import AppLogger
from app.data.choices.gal import BET_OPERATION_TYPES
from app.interfaces.api.serializers.galaxsys.serializer import (
    DataValidator,
    CustomGalaxsysException,
)

LOGGER = AppLogger(__name__)


class WinItemSerializer(DataValidator, serializers.Serializer):
    player_id = serializers.CharField(required=False, allow_null=True)
    game_id = serializers.IntegerField(required=False, allow_null=True)
    round_id = serializers.CharField(required=False, allow_null=True)
    tx_id = serializers.CharField(required=False)
    operation_type = serializers.IntegerField(required=False)
    bet_tx_id = serializers.CharField(required=False, allow_null=True)
    bet_operation_type = serializers.IntegerField(required=False)
    currency_id = serializers.CharField(required=False)
    win_amount = serializers.DecimalField(max_digits=20, decimal_places=6, required=False)
    bonus_ticket_id = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    rake = serializers.CharField(required=False, allow_null=True)
    info = serializers.CharField(required=False)
    win_type = serializers.IntegerField(required=False)
    metadata = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    round_finished = serializers.BooleanField(required=False, allow_null=True)
    package_id = serializers.IntegerField(required=False)

    required_attrs = [
        "player_id",
        "tx_id",
        "bet_operation_type",
        "operation_type",
        "currency_id",
        "win_amount",
        "info",
        "round_finished",
    ]

    def validate_serializer_operation_type(self, operation_type):
        if BET_OPERATION_TYPES.get(operation_type) is None:
            raise CustomGalaxsysException(detail="Incorrect Operation Type", error_code=19)


class WinTransactionSerializer(DataValidator, serializers.Serializer):
    items = WinItemSerializer(many=True, required=False)
    all_or_none = serializers.BooleanField(required=False, default=False)
    provider_id = serializers.CharField(required=False, allow_blank=True)
    required_attrs = [
        "operator_id",
        "timestamp",
        "signature",
        "items",
        "all_or_none",
        "provider_id",
    ]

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
                self.set_user_from_item(item)
                game_id = item.get("game_id")
                player_id = item.get("player_id")
                if game_id is not None:
                    game_id = self.validate_bet_game_id(item=item, response=response)
                    if not game_id:
                        continue
                tx_id = item.get("tx_id")
                exists = GalaxsysItemsRepository.get_item_if_exists(tx_id=tx_id)
                if exists:
                    response.append(
                        {
                            "externalTxId": tx_id,
                            "balance": self.player_balance,
                            "info": 11,
                            "errorCode": 8,
                            "metadata": "",
                        }
                    )
                    continue
                bet_tx_id = item.get("bet_tx_id")
                if bet_tx_id:
                    # check whether bet associated with this win exists
                    exists = GalaxsysItemsRepository.get_item_if_exists(tx_id=bet_tx_id)
                    if not exists:
                        response.append(
                            {
                                "externalTxId": item["tx_id"],
                                "balance": self.player_balance,
                                "info": 11,
                                "errorCode": 7,
                                "metadata": "",
                            }
                        )
                        continue
                    if game_id is None:
                        item["game_id"] = exists.game_id
                    win_exists = GalaxsysItemsRepository.get_win_with_bet_tx_id(
                        bet_tx_id=bet_tx_id
                    )
                    if win_exists:
                        response.append(
                            {
                                "externalTxId": win_exists.tx_id,
                                "balance": self.player_balance,
                                "info": 11,
                                "errorCode": 8,
                                "metadata": "",
                            }
                        )
                        continue
                round_id = item.get("round_id")
                if round_id:
                    round_exists = GalaxsysItemsRepository.get_round_by_id(round_id)
                    if round_exists:
                        if round_exists.reverted:
                            response.append(
                                {
                                    "externalTxId": item["tx_id"],
                                    "balance": self.player_balance,
                                    "info": 11,
                                    "errorCode": 14,
                                    "metadata": "",
                                }
                            )
                            continue
                        first = GalaxsysItemsRepository.get_first_by_round_id(round_id)
                        if not bet_tx_id:
                            item["bet_tx_id"] = first.tx_id
                    else:
                        response.append(
                            {
                                "externalTxId": item["tx_id"],
                                "balance": self.player_balance,
                                "info": 11,
                                "errorCode": 7,
                                "metadata": "",
                            }
                        )
                        continue

                if not round_id and not player_id:
                    # did not pass round_id or bet_tx_id
                    self.user = exists.player.id

                    ...
                # else:
                # save win to db
                GalaxsysItemsRepository.save_win_to_db(
                    item=item, response=response, user=self.user
                )

            except Exception as e:
                msg = f"Error processing win transaction: {e}"
                print(msg)
                LOGGER.exception(msg)
