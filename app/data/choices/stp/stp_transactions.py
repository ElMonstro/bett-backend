import enum


class STPTransactionTypes(enum.Enum):
    """
    possible STP Transaction Types:
    Credit, Debit, Revert
    """

    CREDIT = "CREDIT"
    DEBIT = "DEBIT"
