import uuid

from app.application.repository.wallets import WalletRepository
from app.data import choices
from model_bakery import baker
from django.utils import timezone

from app.application import repository


def fake_deposit_user_account(user, amount):
    WalletRepository.credit(user, amount)
    assert WalletRepository.get_wallet_info(user)[0] == amount, WalletRepository.get_wallet_info(user)[0]
