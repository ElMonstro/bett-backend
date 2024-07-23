from rest_framework import serializers

from app.application.repository.galaxsys.galaxsys_items_repository import GalaxsysItemsRepository
from app.application.utils.loggers import AppLogger
from app.interfaces.api.serializers.galaxsys.serializer import DataValidator

LOGGER = AppLogger(__name__)


class RefundItemSerializer(DataValidator, serializers.Serializer):
    player_id = serializers.CharField(required=False)
    original_tx_id = serializers.CharField(required=False, allow_null=True)
    round_id = serializers.CharField(required=False, allow_null=True)
    refund_round = serializers.BooleanField(required=False)
    info = serializers.CharField(required=False)
    tx_id = serializers.CharField(required=False)
    metadata = serializers.CharField(required=False, allow_blank=True)
    required_items = ["tx_id", "refund_round", "info"]

    def validate(self, attrs):
        self.missing_params_validator(attrs)
        return super().validate(attrs)


class RefundTransactionSerializer(DataValidator, serializers.Serializer):
    items = RefundItemSerializer(many=True, required=False)
    all_or_none = serializers.BooleanField(required=False)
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
        return super().validate(attrs)

    def process(self, response):
        for item in self.validated_data["items"]:
            try:
                self.set_user_from_item(item)
                tx_id = item.get("tx_id")
                refund_round = item.get("refund_round")
                player_id = item.get("player_id")
                exists = GalaxsysItemsRepository.get_item_if_exists(tx_id=tx_id)
                if exists:
                    response.append(
                        {
                            "externalTxId": exists.tx_id,
                            "balance": self.player_balance,
                            "info": 11,
                            "errorCode": 8,
                            "metadata": "",
                        }
                    )
                    continue
                original_tx_id = item.get("original_tx_id")
                if not refund_round:
                    if original_tx_id:
                        # get original associated bet or win
                        original = GalaxsysItemsRepository.get_item_if_exists(tx_id=original_tx_id)
                        if not original:
                            response.append(
                                {
                                    "externalTxId": "",
                                    "balance": self.player_balance,
                                    "info": 11,
                                    "errorCode": 7,
                                    "metadata": "",
                                }
                            )
                            continue
                        if player_id and str(original.player_id) != player_id:
                            response.append(
                                {
                                    "externalTxId": original.tx_id,
                                    "balance": self.player_balance,
                                    "info": 11,
                                    "errorCode": 4,
                                    "metadata": "",
                                }
                            )
                            continue
                        associated_win = GalaxsysItemsRepository.get_win_with_bet_tx_id(
                            bet_tx_id=original_tx_id
                        )
                        if associated_win:
                            response.append(
                                {
                                    "externalTxId": associated_win.tx_id,
                                    "balance": self.player_balance,
                                    "info": 11,
                                    "errorCode": 20,
                                    "metadata": "",
                                }
                            )
                            continue
                        if original.reverted:
                            response.append(
                                {
                                    "externalTxId": original.tx_id,
                                    "balance": self.player_balance,
                                    "info": 11,
                                    "errorCode": 14,
                                    "metadata": "",
                                }
                            )
                            continue
                        # refund the bet.
                        try:
                            if original.win_amount is not None:
                                # is a win, refund it
                                GalaxsysItemsRepository.rollback_win(original)
                            else:
                                GalaxsysItemsRepository.rollback_bet(original)
                            original.save()
                            # save refund transaction to db
                            GalaxsysItemsRepository.save_refund_to_db(item, self.user)
                            response.append(
                                {
                                    "externalTxId": item.get("tx_id"),
                                    "balance": self.player_balance,
                                    "info": 11,
                                    "errorCode": 1,
                                    "metadata": "",
                                }
                            )
                        except Exception as e:
                            response.append(
                                {
                                    "externalTxId": original.tx_id,
                                    "balance": self.player_balance,
                                    "info": 11,
                                    "errorCode": 999,
                                    "metadata": "",
                                }
                            )
                            msg = f"Error rolling back bet: {e}"
                            LOGGER.exception(msg)
                            continue

                if refund_round:
                    round_id = item.get("round_id")
                    round_exists = GalaxsysItemsRepository.get_round_by_id(round_id)
                    if not round_exists:
                        response.append(
                            {
                                "externalTxId": "",
                                "balance": self.player_balance,
                                "info": 11,
                                "errorCode": 7,
                                "metadata": "",
                            }
                        )
                        continue
                    else:
                        if str(round_exists.player_id) != player_id:
                            response.append(
                                {
                                    "externalTxId": round_exists.tx_id,
                                    "balance": self.player_balance,
                                    "info": 11,
                                    "errorCode": 4,
                                    "metadata": "",
                                }
                            )
                            continue
                        if round_exists.reverted:
                            response.append(
                                {
                                    "externalTxId": round_exists.tx_id,
                                    "balance": self.player_balance,
                                    "info": 11,
                                    "errorCode": 14,
                                    "metadata": "",
                                }
                            )
                            continue
                        # refund the round
                        round_transactions = GalaxsysItemsRepository.get_round_items(
                            player_id=player_id, round_id=round_id
                        )
                        try:
                            GalaxsysItemsRepository.refund_round(round_items=round_transactions)
                            round_exists.reverted = True
                            round_exists.save()
                            response.append(
                                {
                                    "externalTxId": round_exists.tx_id,
                                    "balance": self.player_balance,
                                    "info": 11,
                                    "errorCode": 1,
                                    "metadata": "",
                                }
                            )
                        except Exception as e:
                            response.append(
                                {
                                    "externalTxId": round_exists.tx_id,
                                    "balance": self.player_balance,
                                    "info": 11,
                                    "errorCode": 999,
                                    "metadata": "",
                                }
                            )
                            msg = f"***** Error rolling back round: {e}"
                            LOGGER.exception(msg)
                            continue

            except Exception as e:
                msg = f"***** Error rolling back bet: {e}"
                LOGGER.exception(msg)
                continue

        ...
