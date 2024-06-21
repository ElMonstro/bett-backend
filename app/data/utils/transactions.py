from django.utils import timezone

from app.data import choices
from app.data.models.sequence_generator import SequenceGenerator

ZFILL_WIDTH = 8
TRANSACTION_PREFIX = "TX"


def generate_transaction_code(source_type):
    """Generate a transaction code.

    Format: TX/TRF/20240326/00000001
        TX: Transaction code prefix
        TRF: Source prefix
        Date: Date today
        00000001: Sequence
    """
    document_prefix = get_document_prefix(source_type)
    date_now = timezone.now().strftime("%Y%m%d")
    sequence = SequenceGenerator.get_the_next_sequence(source_type, date_now)
    zfill_sequence = sequence.__str__().zfill(ZFILL_WIDTH)

    code_prefix = f"{TRANSACTION_PREFIX}"
    code_suffix = f"{document_prefix}/{date_now}/{zfill_sequence}"

    return f"{code_prefix}/{code_suffix}"


def get_document_prefix(source_type):
    """Get the document prefix."""
    match source_type:
        case choices.TransactionSources.DEPOSIT:
            return choices.SourcePrefixes.DEPOSIT.value
        case choices.TransactionSources.WITHDRAWAL:
            return choices.SourcePrefixes.WITHDRAWAL.value
        case choices.TransactionSources.TRANSFER:
            return choices.SourcePrefixes.TRANSFER.value
        case choices.TransactionSources.BET:
            return choices.SourcePrefixes.BET.value
        case _:
            raise ValueError(
                {"source__type": f"Got invalid document type {source_type}"},
            )
