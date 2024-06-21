import logging

from django.db import transaction
from rest_framework import status

from app.application.repository import WalletRepository
from app.application.repository.rounds import RoundsRepository
from app.data.choices.rounds import RoundTypes

logger = logging.getLogger(__name__)


def refund_transactions(request_data, serializer_class, user):
    logger.info("Inside refund_transactions")
    serializer = serializer_class(data=request_data)
    serializer.is_valid(raise_exception=True)

    @transaction.atomic
    def process_refunds():
        errors = []
        logger.debug("Validated data: {serializer.validated_data}")

        if "refund_transactions" not in serializer.validated_data:
            logger.warning("No 'refund_transactions' found in validated data")
            return {"error": "No refund transactions provided"}, status.HTTP_400_BAD_REQUEST

        refund_transactions = []
        for refund_data in serializer.validated_data["refund_transactions"]:
            result = process_single_refund(refund_data)
            if isinstance(result, dict):
                refund_transactions.append(result)
            else:
                errors.append(result)

        return create_response(refund_transactions, errors)

    return process_refunds()


def process_single_refund(refund_data):
    logger.info("Processing refund data: {refund_data}")
    if not isinstance(refund_data, dict):
        logger.error("Invalid data format")
        return f"Invalid data format: {refund_data}"

    provider_round_id = refund_data.get("originalTxId")
    if not provider_round_id:
        logger.error("No provider_round_id in refund data")
        return f"No provider_round_id in refund data: {refund_data}"

    result = RoundsRepository.get_amounts_and_types(provider_round_id)
    if not result:
        logger.warning("No rounds found for provider_round_id: {provider_round_id}")
        return f"No rounds found for provider_round_id: {provider_round_id}"

    return process_round_result(provider_round_id, result)


def process_round_result(provider_round_id, result):
    for provider_round_id, (amount, round_type) in result.items():
        if amount is None:
            logger.warning("Provider Round ID: {provider_round_id} not found or amount is None")
            return f"Provider Round ID: {provider_round_id} not found or amount is None"

        logger.info(
            "Provider Round ID: %s, Round type: %s, Amount: %s",
            provider_round_id,
            round_type,
            amount,
        )

        if not RoundsRepository.round_exists(provider_round_id):
            logger.error("Round object not found for Provider Round ID: %s", provider_round_id)
            return f"Round object not found for Provider Round ID: {provider_round_id}"

        if RoundsRepository.is_refunded(provider_round_id, round_type):
            logger.warning("Round already refunded for Provider Round ID: %s", provider_round_id)
            return f"Round already refunded for Provider Round ID: {provider_round_id}"

        round_obj = RoundsRepository.get_by_provider_round_id(provider_round_id)
        try:
            return handle_refund(round_obj, round_type, amount)
        except Exception as e:
            logger.exception(
                "Error processing refund for Provider Round ID: %s. Error: %s",
                provider_round_id,
                str(e),  # noqa: TRY401
            )
            return (
                f"Error processing refund for Provider Round ID: {provider_round_id}. Error: {e!s}"
            )

    # Add an explicit return statement at the end of the function
    return f"No valid round found for provider_round_id: {provider_round_id}"


def create_response(refund_transactions, errors):
    if not refund_transactions:
        error_message = "No valid refunds processed. Errors: " + "; ".join(errors)
        logger.error(error_message)
        return {"error": error_message}, status.HTTP_400_BAD_REQUEST

    if errors:
        logger.warning(
            "Processed %s refunds with %s errors",
            len(refund_transactions),
            len(errors),
        )
        return {
            "refund_transactions": refund_transactions,
            "errors": errors,
        }, status.HTTP_207_MULTI_STATUS

    logger.info("Successfully processed %s refunds", len(refund_transactions))
    return refund_transactions, status.HTTP_200_OK


def handle_refund(round_obj, round_type, refund_amount):
    user = round_obj.user
    refund_type = "BET" if round_type == RoundTypes.BET else "WIN"

    logger.info(
        "Handling refund for user %s, type %s, amount %s",
        user,
        refund_type,
        refund_amount,
    )

    if refund_type == "BET":
        WalletRepository.credit(user, refund_amount)
    elif refund_type == "WIN":
        WalletRepository.debit(user, refund_amount)

    round_obj.round_type = RoundTypes.ROLLBACK
    round_obj.refund_amount = refund_amount

    logger.info(
        "Refund processed successfully for provider_round_id: %s",
        round_obj.provider_round_id,
    )

    return {
        "provider_round_id": round_obj.provider_round_id,
        "winAmount": refund_amount,
        "refund_type": refund_type,
    }


def save_round(transaction):
    logger.info("Round saved successfully: %s", transaction.get("roundId"))
    round_data = {
        "user": transaction.get("user"),
        "provider_round_id": transaction.get("roundId"),
        "bet_amount": transaction.get("winAmount"),
        "txid_rounds": transaction.get("txId"),
        "game_id": transaction.get("gameId"),
        "provider": transaction.get("provider"),
        "round_type": RoundTypes.ROLLBACK,
    }
    RoundsRepository.create_round(**round_data)
    logger.info("Round saved successfully: %s", transaction.get("roundId"))
