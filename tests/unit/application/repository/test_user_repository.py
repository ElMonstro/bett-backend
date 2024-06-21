from unittest import TestCase

from app.application.repository import UserRepository


class TestUserRepository(TestCase):

    def test_can_generate_unique_name(self):
        phone_number = "+254757478985"
        unique_name = UserRepository.generate_unique_name(phone_number)
        assert unique_name != phone_number
        assert len(unique_name) == len(phone_number)
        assert unique_name[-1] == phone_number[-1]
