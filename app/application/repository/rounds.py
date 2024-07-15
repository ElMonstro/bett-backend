import logging
from typing import Any

from app.application.repository.base import IRepository
from app.data.models.rounds import Round

logger = logging.getLogger(__name__)


class RoundsRepository(IRepository):
    model = Round

    @classmethod
    def create_round(cls, **kwargs):
        user = kwargs.get("user")
        kwargs.setdefault("occurred_at", cls.now())
        kwargs.setdefault("updated_by", user.pk)
        kwargs.setdefault("created_by", user.pk)

        return cls.model.objects.create(**kwargs)

    @classmethod
    def round_exists(cls, provider_round_id):
        """
        Check round with a given provider_round_id exists.
        """
        return cls.queryset().filter(provider_round_id=provider_round_id).exists()

    @classmethod
    def get_by_provider_round_id(cls, provider_round_id):
        """
        Get round by provider_round_id.
        """
        return cls.queryset().filter(provider_round_id=provider_round_id).first()

    @classmethod
    def is_refunded(cls, provider_round_id, round_type):
        """Check if the round has already been refunded."""
        round = (  # noqa: A001
            cls.queryset()
            .filter(provider_round_id=provider_round_id, round_type="ROLLBACK")
            .first()
        )
        if round:
            return True
        return False

    @classmethod
    def get_amounts_and_types(cls, provider_round_id: str | list[str] | dict[str, Any]):
        """
        Get amounts and round_types for given provider_round_id(s).
        :param provider_round_id: A single provider round ID, a list of provider round IDs,
        or a dictionary with provider round IDs as keys
        :return: A dictionary with provider_round_ids as keys and (amount, round_type) as values
        """
        if isinstance(provider_round_id, str):
            provider_round_ids = [provider_round_id]
        elif isinstance(provider_round_id, dict):
            provider_round_ids = list(provider_round_id.keys())
        else:
            provider_round_ids = provider_round_id

        logger.info("Fetching rounds for provider_round_ids: %s", provider_round_ids)
        rounds = Round.objects.filter(provider_round_id__in=provider_round_ids)
        result = {}

        for round in rounds:  # noqa: A001
            logger.info(
                "Processing round: %s, type: %s, bet_amount: %s, win_amount: %s",
                round.provider_round_id,
                round.round_type,
                round.bet_amount,
                round.win_amount,
            )
            result[round.provider_round_id] = cls._get_round_result(round)

        # Add None for any provider_round_ids not found
        for provider_round in provider_round_ids:
            if provider_round not in result:
                logger.warning("Provider round ID not found: %s", provider_round)
                result[provider_round] = (None, None)

        logger.info("Final result: %s", result)

        # Check for None amounts and log a message
        for provider_round, (amount) in result.items():
            if amount is None:
                logger.warning("Provider Round ID: %s not found or amount is None", provider_round)

        return result

    @classmethod
    def get_by_provider_round_id(cls, provider_round_id):
        """
        Get round by provider_round_id.
        """
        return cls.queryset().filter(provider_round_id=provider_round_id).first()

    @classmethod
    def _get_round_result(cls, round):  # noqa: A002
        if round.round_type == "BET" and round.bet_amount is not None:
            return (round.bet_amount, "BET")
        elif round.round_type == "WIN" and round.win_amount is not None:  # noqa: RET505
            return (round.win_amount, "WIN")
        elif round.bet_amount is not None:
            return (round.bet_amount, "BET")
        elif round.win_amount is not None:
            return (round.win_amount, "WIN")
        else:
            return (None, None)
