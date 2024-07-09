import uuid

from django.db import transaction
from django.utils import timezone
from django.conf import settings

from app.application.repository import RoundsRepository
from app.application.repository import UserRepository
from app.application.repository import WalletRepository
from app.application.repository.base import IRepository
from app.application.utils.loggers import AppLogger
from app.application.utils.tokens import GameToken
from app.data import choices
from app.data.models.galaxsys import GalaxsysRound
from app.data.models.galaxsys.item import GalaxsysItem

LOGGER = AppLogger(__name__)


class GalaxsysItemsRepository(IRepository):
    model = GalaxsysItem

    @classmethod
    def validate_uuid(cls, user_id):
        try:
            uuid.UUID(user_id, version=4)
        except ValueError as e:
            msg = "Invalid UUID"
            raise ValueError(msg) from e

    @classmethod
    def get_item_if_exists(cls, tx_id):
        return (
            cls.model.objects.filter(tx_id=tx_id)
            .first()
        )

    @classmethod
    @transaction.atomic
    def rollback_win(cls, bet_item):
        try:
            user = bet_item.player
            bet_item.reverted = True
            WalletRepository.debit(user=user, amount=bet_item.win_amount)
        except Exception as e:
            LOGGER.exception(e)
            raise

    @classmethod
    @transaction.atomic
    def rollback_bet(cls, bet_item):
        try:
            user = bet_item.player
            bet_item.reverted = True
            WalletRepository.credit(user=user, amount=bet_item.bet_amount)
        except Exception as e:
            LOGGER.exception(e)
            raise

    @classmethod
    def get_round_by_id(cls, round_id):
        return GalaxsysRound.objects.filter(round_id=round_id).first()

    @classmethod
    def save_refund_to_db(cls, item, user):
        try:
            cls.model.objects.create(
                player=user,
                tx_id=item["tx_id"],
                game_id=item.get("game_id"),
                currency_id="KES",
                info=item.get("info"),
                metadata=item.get("metadata"),
                created_by=user.id,
                updated_by=user.id,
                occurred_at=timezone.now(),
                player_id=user.id,
                round_id=item.get("round_id") if item.get("round_id") else "",
            )

        except Exception as e:
            LOGGER.exception(e)
            raise

    @classmethod
    def get_win_with_bet_tx_id(cls, bet_tx_id):
        return cls.model.objects.filter(original_tx_id=bet_tx_id).first()

    @classmethod
    def check_if_round_has_refund(cls, round_id):
        return cls.model.objects.filter(round_id=round_id, reverted=True).exists()

    @classmethod
    @transaction.atomic
    def refund_round(cls, round_items):
        for item in round_items:
            win_amount = item.win_amount
            bet_amount = item.bet_amount
            if bet_amount:
                try:
                    cls.rollback_bet(item)
                    item.save()
                except Exception as e:
                    LOGGER.exception(e)
                    raise
            elif win_amount:
                try:
                    cls.rollback_win(item)
                    item.save()
                except Exception as e:
                    LOGGER.exception(e)
                    raise
            item.save()

    @classmethod
    def refund_items(cls, response, items):
        for item in items:
            refund_round = item.get("refund_round")
            round_id = item.get("round_id")
            if refund_round:
                player_id = item.get("player_id")
                try:
                    cls.validate_uuid(player_id)
                except Exception as e:
                    response.clear()
                    response.append(
                        {
                            {
                                "externalTxId": item.get("tx_id"),
                                "balance": item.get("balance"),
                                "metadata": item.get("metadata"),
                                "info": item.get("info"),
                                "errorCode": 4,
                            }
                        }
                    )
                    continue
                user = UserRepository.get_user_by_id(player_id)

                if round_id:
                    galaxsys_round = cls.get_round_by_id(round_id)
                    if not galaxsys_round:
                        response.append(
                            {
                                "externalTxId": item.get("tx_id"),
                                "balance": 0.0,
                                "info": item.get("info"),
                                "errorCode": 7,
                            }
                        )
                        return
                    else:
                        if galaxsys_round.is_reverted:
                            response.append(
                                {
                                    "externalTxId": item.get("tx_id"),
                                    "balance": 0.0,
                                    "info": item.get("info"),
                                    "errorCode": 14,
                                }
                            )
                            return

                round_transactions = cls.get_round_items(player_id, round_id)
                if len(round_transactions) > 0:
                    for gal_transaction in round_transactions:
                        if str(user.id) != str(gal_transaction.player_id):
                            response.append(
                                {
                                    "externalTxId": gal_transaction.tx_id,
                                    "balance": gal_transaction.balance,
                                    "metadata": gal_transaction.metadata,
                                    "info": gal_transaction.info,
                                    "errorCode": 4,
                                }
                            )
                            continue
                        if gal_transaction.reverted or galaxsys_round.is_reverted:
                            response.append(
                                {
                                    "externalTxId": gal_transaction.tx_id,
                                    "balance": gal_transaction.balance,
                                    "metadata": gal_transaction.metadata,
                                    "info": gal_transaction.info,
                                    "errorCode": 14,
                                }
                            )
                            continue
                        win_amount = gal_transaction.win_amount
                        bet_amount = gal_transaction.bet_amount
                        if win_amount:
                            try:
                                cls.rollback_win(gal_transaction)
                                gal_transaction.save()
                                response.append(
                                    {
                                        "externalTxId": gal_transaction.tx_id,
                                        "balance": gal_transaction.balance,
                                        "metadata": gal_transaction.metadata,
                                        "info": gal_transaction.info,
                                        "errorCode": 1,
                                    }
                                )
                            except Exception as e:
                                response.append(
                                    {
                                        "externalTxId": gal_transaction.tx_id,
                                        "balance": gal_transaction.balance,
                                        "metadata": gal_transaction.metadata,
                                        "info": gal_transaction.info,
                                        "errorCode": 999,
                                    }
                                )
                                continue
                        elif bet_amount:
                            try:
                                cls.rollback_bet(gal_transaction)
                                gal_transaction.save()
                                response.append(
                                    {
                                        "externalTxId": gal_transaction.tx_id,
                                        "balance": gal_transaction.balance,
                                        "metadata": gal_transaction.metadata,
                                        "info": gal_transaction.info,
                                        "errorCode": 1,
                                    }
                                )
                            except Exception as e:
                                LOGGER.exception(e)
                                response.append(
                                    {
                                        "externalTxId": gal_transaction.tx_id,
                                        "balance": gal_transaction.balance,
                                        "metadata": gal_transaction.metadata,
                                        "info": gal_transaction.info,
                                        "errorCode": 999,
                                    }
                                )
                                continue
                try:
                    galaxsys_round.is_reverted = True
                    galaxsys_round.save()
                except Exception as e:
                    LOGGER.exception(e)
            else:
                tx_id = item.get("tx_id")
                if tx_id:
                    item_already_exists = cls.get_item_if_exists(tx_id)
                    if item_already_exists:
                        response.append(
                            {
                                "externalTxId": item.get("tx_id"),
                                "balance": item.get("balance"),
                                "metadata": item.get("metadata"),
                                "info": item.get("info"),
                                "errorCode": 8,
                            }
                        )
                        continue
                original_tx_id = item.get("original_tx_id")
                if original_tx_id:
                    exists = cls.get_item_if_exists(original_tx_id)
                    if not exists:
                        response.append(
                            {
                                "externalTxId": item.get("tx_id"),
                                "balance": 0.0,
                                "metadata": item.get("metadata"),
                                "info": item.get("info"),
                                "errorCode": 7
                            }
                        )
                        continue
                    galaxsys_round = cls.get_round_by_id(exists.round_id)
                    if not galaxsys_round:
                        response.append(
                            {
                                "externalTxId": item.get("tx_id"),
                                "balance": 0.0,
                                "metadata": item.get("metadata"),
                                "info": item.get("info"),
                                "errorCode": 7
                            }
                        )
                        continue
                    else:
                        if galaxsys_round.is_reverted:
                            response.append(
                                {
                                    "externalTxId": item.get("tx_id"),
                                    "balance": 0.0,
                                    "metadata": item.get("metadata"),
                                    "info": item.get("info"),
                                    "errorCode": 14
                                }
                            )
                            continue
                    if exists:
                        reverted = exists.reverted
                        if reverted:
                            response.append(
                                {
                                    "externalTxId": exists.tx_id,
                                    "balance": exists.balance,
                                    "metadata": exists.metadata,
                                    "info": exists.info,
                                    "errorCode": 20,
                                }
                            )
                            continue
                        win_amount = exists.win_amount
                        bet_amount = exists.bet_amount
                        if win_amount:
                            # transaction already has an outcome
                            response.append(
                                {
                                    "externalTxId": exists.tx_id,
                                    "balance": exists.balance,
                                    "metadata": exists.metadata,
                                    "info": exists.info,
                                    "errorCode": 20,
                                }
                            )
                            continue
                        if bet_amount:
                            # is a bet, try to roll it back
                            # check if there is a win associated with this bet
                            associated_win = cls.get_win_with_bet_tx_id(original_tx_id)
                            if associated_win:
                                response.append({
                                    "externalTxId": exists.tx_id,
                                    "balance": exists.balance,
                                    "metadata": exists.metadata,
                                    "info": exists.info,
                                    "errorCode": 20,
                                }
                                )
                            try:
                                cls.rollback_bet(exists)
                                exists.save()
                                response.append(
                                    {
                                        "externalTxId": exists.tx_id,
                                        "balance": exists.balance,
                                        "metadata": exists.metadata,
                                        "info": exists.info,
                                        "errorCode": 1,
                                    }
                                )
                            except Exception as e:
                                LOGGER.exception(e)
                                response.append(
                                    {
                                        "externalTxId": exists.tx_id,
                                        "balance": exists.balance,
                                        "metadata": exists.metadata,
                                        "info": exists.info,
                                        "errorCode": 999,
                                    }
                                )
                                raise
                    else:
                        response.append(
                            {
                                "externalTxId": item.get("tx_id"),
                                "balance": 0.0,
                                "metadata": item.get("metadata"),
                                "info": item.info,
                                "errorCode": 7,
                            }
                        )

    @classmethod
    @transaction.atomic
    def refund_all_or_none_items(cls, response, items):
        for item in items:
            refund_round = item.get("refund_round")
            if refund_round:
                player_id = item.get("player_id")
                try:
                    cls.validate_uuid(player_id)
                except Exception:
                    response.clear()
                    response.append("NULL")
                    raise
                user = UserRepository.get_user_by_id(player_id)
                round_id = item.get("round_id")
                gal_transactions = cls.get_round_items(player_id, round_id)
                if len(gal_transactions) > 0:
                    for gal_transaction in gal_transactions:
                        if str(user.id) != gal_transaction.player_id:
                            response.clear()
                            response.append("NULL")
                            raise
                        if gal_transaction.reverted:
                            response.append(
                                {
                                    "externalTxId": gal_transaction.tx_id,
                                    "balance": gal_transaction.balance,
                                    "metadata": gal_transaction.metadata,
                                    "info": gal_transaction.info,
                                    "errorCode": 14,
                                }
                            )
                            continue
                        win_amount = gal_transaction.win_amount
                        bet_amount = gal_transaction.win_amount
                        if win_amount:
                            try:
                                cls.rollback_bet(gal_transaction)
                                gal_transaction.save()
                                response.append(
                                    {
                                        "externalTxId": gal_transaction.tx_id,
                                        "balance": gal_transaction.balance,
                                        "metadata": gal_transaction.metadata,
                                        "info": gal_transaction.info,
                                        "errorCode": 1,
                                    }
                                )
                            except:
                                response.clear()
                                response.append("NULL")
                                raise
                        elif bet_amount:
                            try:
                                cls.rollback_win(gal_transaction)
                                gal_transaction.save()
                                response.append(
                                    {
                                        "externalTxId": gal_transaction.get("tx_id"),
                                        "balance": gal_transaction.get("balance"),
                                        "metadata": gal_transaction.get("metadata"),
                                        "info": gal_transaction.get("info"),
                                        "errorCode": 1,
                                    }
                                )
                            except:
                                response.clear()
                                response.append("NULL")
                                raise
            else:
                original_tx_id = item.get("original_tx_id")
                if original_tx_id:
                    exists = cls.get_item_if_exists(original_tx_id)
                    if exists:
                        reverted = exists.reverted
                        if reverted:
                            response.append(
                                {
                                    "externalTxId": exists.tx_id,
                                    "balance": exists.balance,
                                    "metadata": exists.metadata,
                                    "info": exists.info,
                                    "errorCode": 20,
                                }
                            )
                            continue
                        win_amount = exists.win_amount
                        bet_amount = exists.bet_amount
                        if win_amount:
                            # transaction already has an outcome
                            response.append(
                                {
                                    "externalTxId": exists.tx_id,
                                    "balance": exists.balance,
                                    "metadata": exists.metadata,
                                    "info": exists.info,
                                    "errorCode": 20,
                                }
                            )
                            continue
                        if bet_amount:
                            # is a bet, try to roll it back
                            try:
                                cls.rollback_bet(exists, response)
                                exists.save()
                                response.append(
                                    {
                                        "externalTxId": exists.tx_id,
                                        "balance": exists.balance,
                                        "metadata": exists.metadata,
                                        "info": exists.info,
                                        "errorCode": 1,
                                    }
                                )
                            except Exception as e:
                                LOGGER.exception(e)
                                response.clear()
                                response.append("NULL")
                                raise

    @classmethod
    def get_round_items(cls, player_id, round_id):
        return cls.model.objects.filter(player_id=player_id, round_id=round_id)

    @classmethod
    @transaction.atomic
    def create_all_or_none_win_items(cls, response, items: list):
        for item in items:
            try:
                user_id = item["player_id"]
                try:
                    cls.validate_uuid(user_id)
                except Exception:
                    response.clear()
                    response.append("NULL")
                    # clear the responses array
                    raise
                user = UserRepository.get_user_by_id(user_id)
                if user.currency != item["currency_id"]:
                    response.clear()
                    response.append("NULL")
                    # clear the responses array
                    raise
                exists = cls.get_item_if_exists(item["tx_id"])
                if exists:
                    response.append(
                        {
                            "externalTxId": exists.id,
                            "balance": exists.balance,
                            "metadata": exists.metadata,
                            "info": exists.info,
                            "errorCode": 8,
                        }
                    )
                    continue
                try:
                    cls.save_win_to_db(item, response, user)
                except Exception as e:
                    LOGGER.exception(e)
                    response.clear()
                    response.append("NULL")
                    # clear the responses array
                    raise
            except Exception as e:
                LOGGER.exception(e)
                response.clear()
                response.append("NULL")
                # clear the responses array
                raise

    @classmethod
    def create_win_items(cls, response, items: list):
        for item in items:
            try:
                user_id = item["player_id"]
                if user_id:
                    try:
                        cls.validate_uuid(user_id)
                    except ValueError as e:
                        response.append(
                            {
                                "externalTxId": "",
                                "balance": 0.0,
                                "metadata": "",
                                "info": item["info"],
                                "errorCode": 4,
                            }
                        )
                        continue
                else:
                    response.append(
                        {
                            "externalTxId": "",
                            "balance": 0.0,
                            "metadata": "",
                            "info": item["info"],
                            "errorCode": 4,
                        }
                    )
                    continue
                user = UserRepository.get_user_by_id(user_id)
                if user.currency != item["currency_id"]:
                    response.append(
                        {
                            "externalTxId": "",
                            "balance": 0.0,
                            "metadata": "",
                            "info": item["info"],
                            "errorCode": 16,
                        }
                    )
                    continue
                if item.get("bet_tx_id"):
                    bet_exists = cls.get_item_if_exists(item["bet_tx_id"])
                    if not bet_exists:
                        response.append(
                            {
                                "externalTxId": item.get("id"),
                                "balance": 0.0,
                                "metadata": item.get("metadata"),
                                "info": item.get("info"),
                                "errorCode": 7,
                            }
                        )
                        continue
                else:
                    game_id = cls.validate_game_id(item, response)
                    if not game_id:
                        continue

                exists = cls.get_item_if_exists(item["tx_id"])
                if exists:
                    response.append(
                        {
                            "externalTxId": exists.id,
                            "balance": exists.balance,
                            "metadata": exists.metadata,
                            "info": exists.info,
                            "errorCode": 8,
                        }
                    )
                    continue
                try:
                    cls.save_win_to_db(item, response, user)
                    continue
                except Exception as e:
                    LOGGER.exception(e)
                    response.append(
                        {
                            "externalTxId": "",
                            "balance": 0.0,
                            "metadata": "",
                            "info": item["info"],
                            "errorCode": 999,
                        }
                    )
                continue
            except Exception as e:
                LOGGER.exception(e)
                response.append(
                    {
                        "externalTxId": "",
                        "balance": 0.0,
                        "metadata": "",
                        "info": item["info"],
                        "errorCode": 999,
                    }
                )
                continue

    @classmethod
    @transaction.atomic
    def create_all_or_none_items(cls, response, items: list, extras: dict):
        for item in items:
            # loop through the items array and
            # create a new  object,
            # if one fails, they will all fail
            game_id = cls.validate_game_id(item, response)
            if not game_id:
                response.clear()
                response.append("NULL")
                raise ValueError("Invalid game id")
            try:
                token = GameToken(item["token"], verify=False)
                item.pop("token", None)
                if item["ignore_expiry"]:
                    ...
                else:
                    try:
                        token.check_exp()
                    except Exception as e:
                        # one item is broken, return
                        LOGGER.exception(e)
                        response.clear()
                        response.append("NULL")
                        # clear the responses array
                        raise
                # check whether token belongs to user with passed player id
                user_id = token["user_id"]
                if user_id != item["player_id"]:
                    response.clear()
                    response.append("NULL")
                    # clear the responses array
                    msg = "Token does not belong to the user with the passed player id"
                    raise ValueError(msg)
                user = UserRepository.get_user_by_id(user_id)
                balance, updated_at = WalletRepository.get_wallet_info(user)
                extras["balance"] = balance
                if user.currency != item["currency_id"]:
                    response.clear()
                    response.append("NULL")
                    # clear the responses array
                    msg = "User currency does not match the currency of the item being processed"
                    raise ValueError(msg)
                exists = cls.get_item_if_exists(item["tx_id"])
                if exists:
                    response.append(
                        {
                            "externalTxId": exists.id,
                            "balance": exists.balance,
                            "metadata": exists.metadata,
                            "info": exists.info,
                            "errorCode": 8,
                        }
                    )
                    continue
                try:
                    cls.save_bet_to_db(item, response, user, extras)
                except Exception as e:
                    LOGGER.exception(e)
                    response.clear()
                    response.append("NULL")
                    # clear the responses array
                    raise
            except Exception as e:
                LOGGER.exception(e)
                response.clear()
                response.append("NULL")
                # clear the responses array
                raise

    @classmethod
    def validate_game_id(cls, item, response):
        game_id = item.get("game_id")
        if game_id:
            if settings.PROJECT_ENVIRONMENT == "Dev":
                game_id = choices.gal.STAGING_GAME_IDS.get(str(game_id))
            else:
                game_id = choices.gal.PROD_GAME_IDS.get(str(game_id))
        if not game_id:
            response.append(
                {
                    "externalTxId": "",
                    "balance": 0,
                    "metadata": "",
                    "info": item.get("info"),
                    "errorCode": 11,
                }
            )
        return game_id

    @classmethod
    @transaction.atomic
    def create_bet_items(cls, response, items, extras):
        """
        Create Galaxsys items from the given list of items.
        All or none is False, so we can fail gracefully
        """
        for item in items:
            game_id = cls.validate_game_id(item, response)
            if not game_id:
                continue
            try:
                token = GameToken(item["token"], verify=False)
                item.pop("token", None)
                if item["ignore_expiry"]:
                    ...
                else:
                    try:
                        token.check_exp()
                    except Exception as e:
                        response.append(
                            {
                                "externalTxId": "",
                                "balance": 0,
                                "metadata": "",
                                "info": item["info"],
                                "errorCode": 3,
                            }
                        )
                        continue
            except Exception as e:
                response.append(
                    {
                        "externalTxId": "",
                        "balance": 0,
                        "metadata": "",
                        "info": item["info"],
                        "errorCode": 2,
                    }
                )
                continue
            try:
                user_id = token["user_id"]
                user = UserRepository.get_user_by_id(user_id)
            except Exception as e:
                user_exists = False
            else:
                user_exists = True

            if not user_exists or user_id != item["player_id"]:
                response.append(
                    {
                        "externalTxId": "",
                        "balance": 0.0,
                        "metadata": "",
                        "info": item["info"],
                        "errorCode": 4,
                    }
                )
                continue
            if user.currency != item["currency_id"]:
                response.append(
                    {
                        "externalTxId": "",
                        "balance": 0.0,
                        "metadata": "",
                        "info": item["info"],
                        "errorCode": 16,
                    }
                )
                continue
            exists = cls.get_item_if_exists(item["tx_id"])
            if exists:
                response.append(
                    {
                        "externalTxId": exists.id,
                        "balance": exists.balance,
                        "metadata": exists.metadata,
                        "info": exists.info,
                        "errorCode": 8,
                    }
                )
                continue
            round_id = item.get("round_id")
            galaxsys_round = cls.get_round_by_id(round_id)
            if not galaxsys_round:
                galaxsys_round = GalaxsysRound.objects.create(round_id=round_id)
            if galaxsys_round.is_reverted:
                response.append(
                    {
                        "externalTxId": "",
                        "balance": 0.0,
                        "metadata": "",
                        "info": item["info"],
                        "errorCode": 14,
                    })
                continue
            try:
                cls.save_bet_to_db(item, response, user, extras)
                continue
            except Exception as e:
                match str(e):
                    case "Insufficient funds":
                        response.append(
                            {
                                "externalTxId": "",
                                "balance": 0.0,
                                "metadata": "",
                                "info": item["info"],
                                "errorCode": 6,
                            }
                        )
                        continue
                    case _:
                        response.append(
                            {
                                "externalTxId": "",
                                "balance": 0.0,
                                "metadata": "",
                                "info": item["info"],
                                "errorCode": 999,
                            }
                        )
                        continue

    @classmethod
    @transaction.atomic
    def save_bet_to_db(cls, item, response=None, user=None, extras=None):
        savepoint = transaction.savepoint()
        try:
            RoundsRepository.create_round(
                user=user,
                provider_round_id=item["tx_id"],
                bet_amount=item["bet_amount"],
                # TODO create a converter for game_id to meaningful game name
                game_id=str(item["game_id"]),
                provider="galaxsys",
            )
            balance, _ = WalletRepository.debit(user, item["bet_amount"])
            # rolled back
            item["balance"] = balance
            item["player_id"] = user.id
            item["created_by"] = user.id
            item["updated_by"] = user.id
            item["occurred_at"] = timezone.now()

            save_round = cls.model.objects.create(
                player=user,
                balance=balance,
                created_by=user.id,
                updated_by=user.id,
                occurred_at=timezone.now(),
                player_id=user.id,
                game_id=item["game_id"],
                tx_id=item["tx_id"],
                bet_amount=item["bet_amount"],
                ignore_expiry=item["ignore_expiry"],
                info=item["info"],
                is_combine_rounds=item.get("is_combine_rounds"),
                operation_type=item["operation_type"],
                round_id=item["round_id"],
                currency_id=item["currency_id"],
                change_balance=item["change_balance"],
            )
            response.append(
                {
                    "externalTxId": save_round.id,
                    "balance": save_round.balance,
                    "metadata": save_round.metadata,
                    "info": save_round.info,
                    "errorCode": 1,
                }
            )
        except Exception as e:
            print(f"***** Error saving bet to db: {e}")
            LOGGER.exception(e)
            transaction.savepoint_rollback(savepoint)
            raise e
        else:
            transaction.savepoint_commit(savepoint)

    @classmethod
    @transaction.atomic
    def save_win_to_db(cls, item, response, user):
        savepoint = transaction.savepoint()
        original_tx_id = item.get("bet_tx_id")
        try:
            game_id = item.get("game_id")
            RoundsRepository.create_round(
                user=user,
                provider_round_id=item["tx_id"],
                win_amount=item["win_amount"],
                # TODO create a converter for game_id to meaningful game name
                game_id=game_id,
                provider="galaxsys",
                # round_type=choices.RoundTypes.WIN,
            )
            balance, _ = WalletRepository.credit(user, item["win_amount"])

            save_round = cls.model.objects.create(
                balance=balance,
                game_id=game_id,
                player_id=user.id,
                created_by=user.id,
                updated_by=user.id,
                operation_type=item.get("operation_type"),
                occurred_at=timezone.now(),
                original_tx_id=original_tx_id if original_tx_id else "",
                tx_id=item.get("tx_id"),
                currency_id=item.get("currency_id"),
                round_id=item.get("round_id") or item.get("bet_tx_id"),
                info=item.get("info"),
                metadata=item.get("metadata"),
                win_amount=item.get("win_amount"),
            )
            response.append(
                {
                    "externalTxId": save_round.id,
                    "balance": save_round.balance,
                    "metadata": save_round.metadata,
                    "info": save_round.info,
                    "errorCode": 1,
                }
            )
        except Exception as e:
            print(f"***** Error saving win to db: {e}")
            transaction.savepoint_rollback(savepoint)
            raise
        else:
            transaction.savepoint_commit(savepoint)

    @classmethod
    @transaction.atomic
    def create_bet_item(cls):

        ...
