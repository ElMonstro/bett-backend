"""Logic that is used to post transfer entries."""

from app.application.posting_rules.base import PostingRuleAccountingBase
from app.application.posting_rules.events import Event
from app.data import choices
from app.data.choices.accounts import AccountIdentifier
from app.data.models import Account
from app.data.models import Transfer


class PostTransferEntry:
    """Post transfer entry event.

    This class is responsible for posting transfer entries.
    """

    def __init__(
        self,
        transfer_id,
        user,
        is_reversal=False,  # noqa: FBT002
        agreement=None,
    ):
        """Constructor for a transfer entry."""
        self.transfer_id = transfer_id
        self.user = user
        self.agreement = agreement
        self.is_reversal = is_reversal
        self._transfer = None

    def get_transfer(self):
        """Get Transfer object.

        Returns: Transfer object.
        """
        if self._transfer:
            return self._transfer
        self._transfer = Transfer.objects.get(pk=self.transfer_id)
        return self._transfer

    def create_transfer_data(self):
        """Create a transfer accounting event."""
        transfer = self.get_transfer()
        return {
            "event_type": "transfer",
            "is_reversal": self.is_reversal,
            "is_processed": False,
            "document_id": self.transfer_id,
            "source_type": "transfer",
            "amount": transfer.amount,
            "transfer_method": transfer.transfer_method,
            "currency": transfer.currency,
            "occurred_at": transfer.created_at,
        }

    def generate_accounting_event(self):
        """Create a transfer accounting event."""
        data = self.create_transfer_data()
        event = Event(
            data=data,
            user=self.user,
        )
        event.process()


def transfer_callback_event(message):
    """Process transfer entry event."""
    transfer_id = message["payload"]["document_id"]
    is_reversal = message["payload"].get("is_reversal", False)
    agreement = message["payload"].get("agreement", None)

    transfer_entry = PostTransferEntry(
        transfer_id=transfer_id,
        is_reversal=is_reversal,
        agreement=agreement,
    )
    transfer_entry.generate_accounting_event()


class TransferPostingRule(PostingRuleAccountingBase):
    """Posting rule for transfer entries."""

    def handle_withdraw_event(  # noqa: PLR0913
        self,
        player_account_id,
        bets_account_id,
        amount,
        defaults,
        source,
        is_reversal,
        occurred_at,
    ):
        """Generate correct withdraw entries."""
        dr_entry_values = {
            "account_id": player_account_id,
            "dr_amount": amount,
        }
        cr_entry_values = {
            "account_id": bets_account_id,
            "cr_amount": amount,
        }
        description = f"Withdraw of {amount} as wager for game transfer"

        if is_reversal:
            dr_entry_values = {
                "account_id": bets_account_id,
                "dr_amount": amount,
            }
            cr_entry_values = {
                "account_id": player_account_id,
                "cr_amount": amount,
            }
            description = f"Reversion of: {description}"

        return self.transaction(
            dr_values=dr_entry_values,
            cr_values=cr_entry_values,
            defaults=defaults,
            source=source,
            desc=description,
            transacted_at=occurred_at,
            amount=amount,
        )

    def handle_deposit_bet_lost_event(  # noqa: PLR0913
        self,
        bets_revenue_account_id,
        bets_account_id,
        amount,
        defaults,
        source,
        is_reversal,
        occurred_at,
    ):
        """Generate correct sale entries."""
        dr_entry_values = {
            "account_id": bets_account_id,
            "dr_amount": amount,
        }
        cr_entry_values = {
            "account_id": bets_revenue_account_id,
            "cr_amount": amount,
        }
        description = f"Deposit of {amount} on bet lost."

        if is_reversal:
            dr_entry_values = {
                "account_id": bets_account_id,
                "dr_amount": amount,
            }
            cr_entry_values = {
                "account_id": bets_revenue_account_id,
                "cr_amount": amount,
            }
            description = f"Reversion of: {description}"
        return self.transaction(
            dr_values=dr_entry_values,
            cr_values=cr_entry_values,
            defaults=defaults,
            source=source,
            desc=description,
            transacted_at=occurred_at,
            amount=amount,
        )

    def handle_deposit_bet_won_event_bet_amount_placed(  # noqa: PLR0913
        self,
        player_account_id,
        bets_account_id,
        amount,
        defaults,
        source,
        is_reversal,
        occurred_at,
    ):
        """Generate correct sale entries."""
        dr_entry_values = {
            "account_id": bets_account_id,
            "dr_amount": amount,
        }
        cr_entry_values = {
            "account_id": player_account_id,
            "cr_amount": amount,
        }
        description = f"Return of {amount} on wager for bet placed."

        if is_reversal:
            dr_entry_values = {
                "account_id": bets_account_id,
                "dr_amount": amount,
            }
            cr_entry_values = {
                "account_id": player_account_id,
                "cr_amount": amount,
            }
            description = f"Reversion of: {description}"
        return self.transaction(
            dr_values=dr_entry_values,
            cr_values=cr_entry_values,
            defaults=defaults,
            source=source,
            desc=description,
            transacted_at=occurred_at,
            amount=amount,
        )

    def handle_deposit_bet_won_event_expense_incurred_amount(  # noqa: PLR0913
        self,
        player_account_id,
        bets_loss_id,
        amount,
        defaults,
        source,
        is_reversal,
        occurred_at,
    ):
        """Generate correct sale entries."""
        dr_entry_values = {
            "account_id": bets_loss_id,
            "dr_amount": amount,
        }
        cr_entry_values = {
            "account_id": player_account_id,
            "cr_amount": amount,
        }
        description = f"Expense of {amount} on bet won"

        if is_reversal:
            dr_entry_values = {
                "account_id": bets_loss_id,
                "dr_amount": amount,
            }
            cr_entry_values = {
                "account_id": player_account_id,
                "cr_amount": amount,
            }
            description = f"Reversion of: {description}"
        return self.transaction(
            dr_values=dr_entry_values,
            cr_values=cr_entry_values,
            defaults=defaults,
            source=source,
            desc=description,
            transacted_at=occurred_at,
            amount=amount,
        )

    def transactions(self, event):
        """Handle a transfer entry."""
        _transactions = []
        source, player = self.source_and_user(event)
        currency = event.data.get("currency", None)
        defaults = self.accounting_entry_defaults(event, currency=currency)
        is_reversal = event.data.get("is_reversal", False)
        occurred_at = event.data.get("occurred_at")
        amount = event.data.get("amount", None)
        transfer_method = event.data.get("transfer_method")
        if amount is None:
            error_message = "Amount is required."
            self.errors.append(error_message)

        player_account = player.player_account
        if player_account is None:
            error_message = "Customer receivable account does not exist."
            self.errors.append(error_message)

        player_account_id = player_account.id
        bets_account = self.fetch_object(
            Account,
            identifier=AccountIdentifier.BETS,
            err_msg="Bets liability account does not exist.",
        )
        bets_account_id = bets_account.id

        if transfer_method == choices.TransferMethods.WITHDRAW:
            t = self.handle_withdraw_event(
                player_account_id,
                bets_account_id,
                amount,
                defaults,
                source,
                is_reversal,
                occurred_at,
            )
            _transactions.append(t)

        if transfer_method == "DEPOSIT_BET_LOST":
            bets_revenue_account = self.fetch_object(
                Account,
                identifier=AccountIdentifier.BET_REVENUE,
                err_msg="Bets revenue account does not exist.",
            )
            bets_revenue_account_id = bets_revenue_account.id

            t = self.handle_deposit_bet_lost_event(
                bets_revenue_account_id,
                bets_account_id,
                amount,
                defaults,
                source,
                is_reversal,
                occurred_at,
            )
            _transactions.append(t)

        if transfer_method == "DEPOSIT_BET_WON":
            bets_loss = self.fetch_object(
                Account,
                identifier=AccountIdentifier.BET_LOSSES,
                err_msg="Bets loss account does not exist.",
            )
            bets_loss_id = bets_loss.id

            t = self.handle_deposit_bet_won_event_bet_amount_placed(
                player_account_id,
                bets_account_id,
                amount,
                defaults,
                source,
                is_reversal,
                occurred_at,
            )
            _transactions.append(t)

            t = self.handle_deposit_bet_won_event_expense_incurred_amount(
                player_account_id,
                bets_loss_id,
                amount,
                defaults,
                source,
                is_reversal,
                occurred_at,
            )
            _transactions.append(t)

        return _transactions

    def process(self, event):
        """Process a transfer entries."""
        self.blow_up_if_errors()
        transactions = self.transactions(event)
        for transaction in transactions:
            transaction.save()
