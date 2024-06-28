import hashlib
import hmac
import secrets
from datetime import timedelta

from django.core.cache import cache
from rest_framework_simplejwt.tokens import Token


class GameToken(Token):
    """A specialized subclass of Token for generating tokens specifically for
    game-related use cases."""

    TOKEN_LIFETIME = timedelta(minutes=120)
    TOKEN_TYPE = "game"  # noqa: S105
    token_type = TOKEN_TYPE
    lifetime = TOKEN_LIFETIME


class TransientToken:
    """
    A class for generating transient tokens for use in the application.
    uses hmac and user id for token generation
    This token uses the sliding window technique and relies on django caching.
    """

    @classmethod
    def generate_token_for_user(cls, user_id):
        """
        generates a transient token for the user
        """
        nonce = secrets.token_urlsafe(32)
        message = f"{user_id}:{nonce}"
        token = hmac.new(
            b"{settings.TOKEN_SECRET_KEY}", message.encode(), hashlib.sha256
        ).hexdigest()[:32]
        cache.set(user_id, token, timeout=7200)
        cache.set(token, user_id, timeout=7200)
        return token

    @classmethod
    def validate_and_refresh_token_for_user(cls, user_id):
        token = cache.get(user_id)
        if token:
            cache.set(user_id, token, timeout=7200)
            cache.set(token, user_id, timeout=7200)
            return token
        return None

    @classmethod
    def validate_and_refresh_token(cls, token):
        user_id = cache.get(token)
        if user_id:
            cache.set(user_id, token, timeout=7200)
            cache.set(token, user_id, timeout=7200)
            return token
        return None

    @classmethod
    def get_user_token(cls, user_id):
        return cache.get(user_id)

    @classmethod
    def get_user(cls, token):
        return cache.get(token)
