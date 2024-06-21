from app.data import choices

HEADING_DATA = [
    {
        "name": choices.AccountNaming.ASSET_HEADING.value,
        "balance_type": choices.BalanceType.DEBIT,
        "number": choices.HeadingNumbers.ASSET.value,
        "heading_type": choices.HeadingType.ASSET,
    },
    {
        "name": choices.AccountNaming.LIABILITY_HEADING.value,
        "balance_type": choices.BalanceType.CREDIT,
        "number": choices.HeadingNumbers.LIABILITY.value,
        "heading_type": choices.HeadingType.LIABILITY,
    },
    {
        "name": choices.AccountNaming.REVENUE_HEADING.value,
        "balance_type": choices.BalanceType.CREDIT,
        "number": choices.HeadingNumbers.REVENUE.value,
        "heading_type": choices.HeadingType.REVENUE,
    },
    {
        "name": choices.AccountNaming.EXPENSE_HEADING.value,
        "balance_type": choices.BalanceType.DEBIT,
        "number": choices.HeadingNumbers.EXPENSE.value,
        "heading_type": choices.HeadingType.EXPENSE,
    },
]


def accounts_setup_data(callback):
    return [
        {
            "name": choices.AccountNaming.CASH.value,
            "description": choices.AccountNaming.CASH_DESCRIPTION.value,
            "heading": callback(choices.HeadingNumbers.ASSET.value),
            "identifier": choices.AccountIdentifier.CASH,
        },
        {
            "name": choices.AccountNaming.PLAYER_CONTROL.value,
            "description": choices.AccountNaming.PLAYER_CONTROL_DESCRIPTION.value,
            "heading": callback(choices.HeadingNumbers.LIABILITY.value),
            "identifier": choices.AccountIdentifier.PLAYER,
            "control": True,
        },
        {
            "name": choices.AccountNaming.BETS.value,
            "description": choices.AccountNaming.BETS_DESCRIPTION.value,
            "heading": callback(choices.HeadingNumbers.LIABILITY.value),
            "identifier": choices.AccountIdentifier.BETS,
        },
        {
            "name": choices.AccountNaming.BET_REVENUE.value,
            "description": choices.AccountNaming.BET_REVENUE_DESCRIPTION.value,
            "heading": callback(choices.HeadingNumbers.REVENUE.value),
            "identifier": choices.AccountIdentifier.BET_REVENUE,
        },
        {
            "name": choices.AccountNaming.BET_LOSSES.value,
            "description": choices.AccountNaming.BET_LOSSES_DESCRIPTION.value,
            "heading": callback(choices.HeadingNumbers.EXPENSE.value),
            "identifier": choices.AccountIdentifier.BET_LOSSES,
        },
    ]
