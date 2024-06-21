from unittest.mock import patch
import uuid

from app.application.repository import UserRepository
from app.application.utils import tokens
from app.data import choices
from tests.base import AbstractAPITestCase
from model_bakery import baker
from rest_framework import status
from app.interfaces.api.serializers import spribe as spribe_serializers
from tests.integration.api.games.utils import fake_deposit_user_account


class SpribeMixin(AbstractAPITestCase):
    def setUp(self):
        super().setUp()
        self.user = UserRepository.create_player(phone_number="+254712345678", password="incorrect")
        self.user.is_active = True
        self.user.save()
        self.user.groups.add(self.player_role)

    def test_can_generate_token_for_user(self):
        self.force_login(self.user)
        response = self.client.post("/spribe/token", data={}, format='json')
        assert response.status_code == status.HTTP_200_OK, response.data
        assert "token" in response.data
        assert "user_id" in response.data
        assert response.data["user_id"] == str(self.user.pk)

    def test_can_authenticate(self):
        token = tokens.GameToken.for_user(self.user)
        payload = {
            "user_token": str(token),
            "session_token": "SESIOASNEUOJAS",
            "platform": "mobile",
            "currency": choices.Currencies.ETB,
        }
        response = self.client.post("/spribe/auth", data=payload)
        assert response.status_code == status.HTTP_200_OK, response.data
        assert response.data == {
            "code": 200,
            "message": "Ok",
            "data": {
                "balance": 0,
                "currency": "ETB",
                "user_id": self.user.pk,
                "username": self.user.username,
            },
        }

    def test_invalid_token(self):
        payload = {
            "user_token": "INVALIDTOKENITA",
            "session_token": "SESIOASNEUOJAS",
            "platform": "mobile",
            "currency": choices.Currencies.ETB,
        }
        response = self.client.post("/spribe/auth", data=payload)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED, response.data
        assert response.data["message"].__str__() == "Token is invalid or expired."
        assert response.data["code"].__str__() == "401"

    def test_server_error(self):
        payload = {
            "user_token": "INVALIDTOKENITA",
            "session_token": "SESIOASNEUOJAS",
            "platform": "mobile",
            "currency": choices.Currencies.ETB,
        }
        with patch.object(spribe_serializers.Auth, "pre_process") as mock_obj:
            mock_obj.side_effect = ValueError
            response = self.post_request("/spribe/auth", payload=payload)
            assert (
                    response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
            ), response.data
            assert (
                    response.data["message"].__str__()
                    == "Something went wrong while processing the request."
            )
            assert response.data["code"].__str__() == "500"
