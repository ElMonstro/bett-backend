from app.data import choices
from app.data.models.wallet import UserWallet
from app.interfaces.api.viewsets import users as user_viewsets
from rest_framework import status
from model_bakery import baker

from tests.base import AbstractAPITestCase


class TestRegisterUser(AbstractAPITestCase):
    def setUp(self) -> None:
        super().setUp()
        self.view = user_viewsets.User()

    def test_can_register_user(self):
        payload = {"phone_number": "+254712345678", "password": "incorrect"}
        url = "/v1/users/register/"
        response = self.client.post(url, data=payload)
        assert response.status_code == status.HTTP_201_CREATED, response.data
        assert response.data["username"] == payload["phone_number"]
        assert response.data["roles"] == [{"name": "PLAYER-ROLE"}]

    def test_can_verify_registered_user(self):
        user = baker.make("data.User", phone_number="+254712345679")
        otp = baker.make(
            "data.OTPToken",
            code="12505",
            user=user,
            action=choices.Tokens.USER_REGISTRATION,
        )
        payload = {"phone_number": "+254712345679", "otp": "12505"}
        url = "/v1/users/verify/"
        response = self.client.post(url, data=payload)
        assert response.status_code == status.HTTP_200_OK, response.data
        user.refresh_from_db()
        otp.refresh_from_db()
        assert user.is_active
        assert otp.deleted

    def test_can_get_pw_reset_access_token(self):
        user = baker.make("data.User", phone_number="+254712345679")
        otp = baker.make(
            "data.OTPToken",
            code="12505",
            user=user,
            action=choices.Tokens.PASSWORD_RESET,
        )
        payload = {"phone_number": "+254712345679", "otp": "12505"}
        url = "/v1/users/verify_pw_otp/"
        response = self.client.post(url, data=payload)
        assert response.status_code == status.HTTP_200_OK, response.data
        assert response.data["access_token"] is not None

    def test_can_reset_password(self):
        user = baker.make("data.User", phone_number="+254712345679", password="old_password")
        otp = baker.make(
            "data.OTPToken",
            code="12505",
            user=user,
            action=choices.Tokens.PASSWORD_RESET,
        )
        payload = {"phone_number": "+254712345679", "otp": "12505"}
        url = "/v1/users/verify_pw_otp/"
        response = self.client.post(url, data=payload)
        assert response.status_code == status.HTTP_200_OK, response.data
        assert response.data["access_token"] is not None
        access_token = response.data["access_token"]
        url = "/v1/users/reset_pw/"
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + access_token)
        payload = {"password": "new_password"}
        response = self.client.post(url, data=payload)
        assert response.status_code == status.HTTP_200_OK, response.data
        from django.contrib.auth.hashers import check_password
        user.refresh_from_db()
        is_valid = check_password("new_password", user.password)
        assert is_valid

    def test_can_get_balance(self):
        user = baker.make("data.User", phone_number="+254712345679")
        wallet = baker.make("data.UserWallet", user=user, balance=1000)
        self.force_login(user)
        url = "/v1/users/balance/"
        response = self.client.get(url)
        assert response.status_code == status.HTTP_200_OK, response.data
        assert response.data["balance"] == 1000
