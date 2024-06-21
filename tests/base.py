from django.test import TestCase
from rest_framework.test import APITestCase

from app.data import choices
from app.data.utils.users import RolesSetup, SystemUserSetup
from django.contrib.auth.models import Group

from app.application import repository


class SetupMixin:
    def process_setup(self):
        RolesSetup().process()
        SystemUserSetup().process()

    @property
    def player_role(self):
        return Group.objects.filter(name=choices.Roles.PLAYER.value).get()

    def post_request(self, url, payload):
        return self.client.post(url, payload)


class AbstractTestCase(SetupMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.process_setup()


class AbstractAPITestCase(SetupMixin, APITestCase):

    def setUp(self):
        super().setUp()
        self.process_setup()

    def force_login(self, user):
        self.client.force_login(user)
