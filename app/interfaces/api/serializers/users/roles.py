from django.contrib.auth.models import Group
from rest_framework import serializers


class Roles(serializers.ModelSerializer):
    """Serializer used when listing all roles."""

    class Meta:
        model = Group
        fields = ["name"]
