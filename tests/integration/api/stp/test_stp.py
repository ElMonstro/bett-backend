from django.utils import timezone

from rest_framework import status
from app.application.repository import UserRepository, RoundsRepository
from app.application.repository.stp.stptransactions import STPTransactionRepository
from app.data.models import ApiKey, UserWallet
from app.application.utils.tokens import TransientToken
from app.interfaces.api.viewsets import stp as stp_viewsets
from app.data.models.stp import STPTransaction
from config import settings
from tests.base import AbstractAPITestCase


class TestSTP(AbstractAPITestCase):
    def setUp(self) -> None:
        super().setUp()
        self.user = UserRepository.create_player(phone_number="+254712345678", password="incorrect")
        self.user_wallet = UserWallet.objects.filter(user=self.user).first()
        self.initial_balance = 101.76
        self.user_wallet.balance = self.initial_balance
        self.user_wallet.save()
        self.view = stp_viewsets.Stp()
        self.api_key = ApiKey.objects.create(name="test", description="test", occurred_at=timezone.now(),
                                             created_by=self.user.id, updated_by=self.user.id)

        self.token = TransientToken.generate_token_for_user(user_id=self.user.id)
        self.payload_credit = {
            "transactionId": "1224gry5tu",
            "gameId": "1224gry5tasu",
            "gameKind": "jdkgheruihf",
            "gamePlayId": "1224gry5asadfw",
            "gameVariant": "sfsfete",
            "transactionType": 'CREDIT',
            "payout": {
                "amount": 1200,
                "currency": "KES"},
            "payoutFactor": 1.25,
            "isFreeRound": True,
            "freeRoundCondition": {
                "campaign": "adhhadfgyatd",
                "conversion": {
                    "value": 100,
                    "currency": "KES"
                }

            }
        }
        self.payload_debit = {
            "transactionId": "1224gry5tu45",
            "gameId": "1224gry5tasu",
            "gameKind": "jdkgheruihf",
            "gameVariant": "sfsfete",
            "gamePlayId": "1224gry5asadfw",
            "transactionType": 'DEBIT',
            "stake": {
                "amount": 100,
                "currency": "KES"
            }, "isFreeRound": True,
            "freeRoundCondition": {
                "campaign": "adhhadfgyatd",
                "conversion": {
                    "value": 100,
                    "currency": "KES"
                }

            }
        }
        self.headers = {
            'REMOTE_ADDR': "192.168.42.44",
            "HTTP_X-STP-API-KEY": str(self.api_key.identifier),
            "HTTP_X-STP-TOKEN": str(self.token)
        }
        self.client.credentials(**self.headers)

    def test_can_generate_token(self):
        self.client.force_authenticate(user=self.user)
        url = "/stp/token"
        response = self.client.post(url)
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['token'] is not None
        assert response.data['token'] == self.token

    def test_can_get_player_details(self):
        url = "/stp/player"
        response = self.client.get(url)
        assert response.status_code == 200
        assert response.data["accountId"] == str(self.user.id)
        assert response.data["displayName"] == self.user.name
        assert response.data["balance"]["amount"] == int(self.user_wallet.balance * 100)
        assert type(response.data["balance"]["amount"]) is int

    def test_can_debit(self):
        self.client.force_authenticate(user=self.user)
        url = f"/stp/wallet/{self.user.id}/debit"
        self.view = stp_viewsets.STPWallet()
        response = self.client.post(url, data=self.payload_debit, format='json')
        assert response.status_code == status.HTTP_200_OK
        assert response.data['operatorTransactionId'] is not None
        assert (response.data['balance']['amount'] == int(self.user_wallet.balance * 100)
                - self.payload_debit['stake']['amount'])
        self.user_wallet.refresh_from_db()
        assert float(self.user_wallet.balance) == float(
            self.initial_balance - (self.payload_debit['stake']['amount'] / 100))

    def test_can_credit(self):
        url = f"/stp/wallet/{self.user.id}/credit"
        self.view = stp_viewsets.STPWallet()
        response = self.client.post(url, data=self.payload_credit, format='json')
        assert response.status_code == status.HTTP_200_OK
        assert response.data['operatorTransactionId'] is not None
        assert response.data['balance']['amount'] == (self.user_wallet.balance * 100) + self.payload_credit['payout'][
            'amount']
        self.user_wallet.refresh_from_db()
        assert float(self.user_wallet.balance) == float(self.initial_balance) + float(
            self.payload_credit['payout']['amount'] / 100)

    def test_can_get_stp_transaction(self):
        self.transaction = STPTransaction.objects.create(balance=1200, account_id=self.user.id,
                                                         occurred_at=timezone.now(),
                                                         transaction_id=self.payload_debit['transactionId'],
                                                         game_id=self.payload_debit['gameId'],
                                                         game_kind=self.payload_debit['gameKind'],
                                                         game_variant=self.payload_debit['gameVariant'],
                                                         game_play_id=self.payload_debit['gamePlayId'],
                                                         transaction_type=self.payload_debit['transactionType'],
                                                         )
        url = f"/stp/wallet/{self.user.id}/{self.transaction.transaction_id}"
        self.view = stp_viewsets.STPWallet()
        response = self.client.get(url)
        self.transaction.refresh_from_db()
        assert response.status_code == status.HTTP_200_OK

    def test_can_revert_stp_transaction(self):
        self.client.force_authenticate(user=self.user)
        self.transaction = STPTransaction.objects.create(balance=1200, account_id=self.user.id,
                                                         occurred_at=timezone.now(),
                                                         transaction_id=self.payload_debit['transactionId'],
                                                         game_id=self.payload_debit['gameId'],
                                                         game_kind=self.payload_debit['gameKind'],
                                                         game_variant=self.payload_debit['gameVariant'],
                                                         game_play_id=self.payload_debit['gamePlayId'],
                                                         transaction_type=self.payload_debit['transactionType'],
                                                         stake_amount=self.payload_debit['stake']['amount'])
        transaction_round = RoundsRepository.create_round(user=self.user,
                                                          provider_round_id=self.transaction.game_play_id,
                                                          bet_amount=self.payload_debit.get("stake").get(
                                                              "amount") / 100,
                                                          win_amount=None, game_id=self.payload_debit.get("gameId"),
                                                          provider="stp")
        url = f"/stp/wallet/{self.user.id}/{self.transaction.transaction_id}"
        self.view = stp_viewsets.STPWallet()
        response = self.client.delete(url)
        self.transaction.refresh_from_db()
        transaction_round.refresh_from_db()
        assert response.status_code == status.HTTP_200_OK
        assert self.transaction.reverted is True
        assert transaction_round.refund_amount == self.payload_debit.get("stake").get("amount") / 100

    def test_cannot_access_stp_endpoints_without_whitelisted_ip(self):
        self.headers['REMOTE_ADDR'] = "420.69"
        self.client.credentials(**self.headers)
        url = "/stp/player"
        response = self.client.get(url)
        assert response.status_code == 401
        assert response.data['detail'] == "IP address not allowed"

    def tearDown(self):
        super().tearDown()
