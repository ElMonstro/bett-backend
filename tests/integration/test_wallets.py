from unittest import TestCase

from app.application.repository import UserRepository
from app.application.repository.wallets import WalletRepository
from app.data.models import UserWallet
from tests.base import AbstractAPITestCase
from app.interfaces.api.viewsets import users as user_viewsets
from rest_framework import status
from model_bakery import baker


class TestWallets(AbstractAPITestCase):
    def setUp(self):
        super().setUp()
        self.view = user_viewsets.User()

    def test_user_wallet_created_on_user_registration(self):
        user = UserRepository.create_player(phone_number="+254712345678", password="incorrect")
        user.refresh_from_db()
        assert UserWallet.objects.filter(user=user).exists()

    def test_cannot_debit_negative_amount(self):
        user = UserRepository.create_player(phone_number="+254712345678", password="incorrect")
        user.refresh_from_db()
        debit_amount = -100
        with self.assertRaises(ValueError) as context:
            WalletRepository.debit(user, debit_amount)
        assert str(context.exception) == "Debit amount must be greater than 0"

    def test_cannot_credit_negative_amount(self):
        user = UserRepository.create_player(phone_number="+254712345678", password="incorrect")
        user.refresh_from_db()
        credit_amount = -100
        with self.assertRaises(ValueError) as context:
            WalletRepository.credit(user, credit_amount)
        assert str(context.exception) == "Credit amount must be greater than 0"

    def test_cannot_debit_amount_larger_than_balance(self):
        user = UserRepository.create_player(phone_number="+254712345678", password="incorrect")
        user.refresh_from_db()
        user_wallet = UserWallet.objects.filter(user=user).first()
        wallet_balance = user_wallet.balance
        debit_amount = wallet_balance + 100  # make debit amount larger than wallet balance by 100
        with self.assertRaises(ValueError) as context:
            WalletRepository.debit(user, debit_amount)
        assert str(context.exception) == "Insufficient funds"

    def test_can_credit(self):
        user = UserRepository.create_player(phone_number="+254712345678", password="incorrect")
        user_wallet = UserWallet.objects.filter(user=user).first()
        wallet_balance = user_wallet.balance
        credit_amount = 200
        WalletRepository.credit(user=user, amount=credit_amount)
        user_wallet.refresh_from_db()
        assert user_wallet.balance == wallet_balance + credit_amount

    def test_can_debit(self):
        user = UserRepository.create_player(phone_number="+254712345678", password="incorrect")
        user_wallet = UserWallet.objects.filter(user=user).first()
        user_wallet.balance = 2000  # give the user an initial balance of 2000 in order to be able to debit
        user_wallet.save()
        user_wallet.refresh_from_db()
        wallet_balance = user_wallet.balance
        debit_amount = 200
        WalletRepository.debit(user=user, amount=debit_amount)
        user_wallet.refresh_from_db()
        assert user_wallet.balance == wallet_balance - debit_amount
