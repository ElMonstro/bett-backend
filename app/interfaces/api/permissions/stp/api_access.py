import uuid

from django.conf import settings
from django.core.cache import cache
from rest_framework import authentication
from rest_framework.exceptions import AuthenticationFailed

from app.application.utils.loggers import AppLogger
from app.data.models.api_keys import ApiKey

LOGGER = AppLogger(__name__)


def check_ip_address_in_whitelist(client_ip):
    """
    checks whether the IP address is in whitelisted IPs
    """
    stp_whitelist_ips_str = settings.STP_WHITELIST_IPS
    # create a list if stp_whitelist_ips_str is not empty
    stp_whitelist_ips = (
        [ip.strip() for ip in stp_whitelist_ips_str.split(",")] if stp_whitelist_ips_str else []
    )

    return client_ip in stp_whitelist_ips


class IsProvidedWithValidAPIKey(authentication.BaseAuthentication):
    """
    Custom authentication class for validating whether
     the provided api key exists within the database
     and whether it is active
    """

    message = "Invalid API key"

    def authenticate(self, request):
        # TODO
        # get client IP from request dict
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            client_ip = x_forwarded_for.split(",")[0]
        else:
            client_ip = request.META.get("REMOTE_ADDR")
        msg = f"validating stp request from IP address {client_ip}"
        LOGGER.info(msg)
        if not check_ip_address_in_whitelist(client_ip):
            error_msg = "IP address not allowed"
            msg = f"request from IP address {client_ip} " f"denied, not in whitelist"
            LOGGER.info(msg)
            raise AuthenticationFailed(error_msg)
        api_key = request.headers.get("x-stp-api-Key")
        if api_key:
            try:
                # check whether api key exists in the database and whether it is active
                uuid.UUID(api_key)
                api_key_obj = cache.get(api_key)
                if api_key_obj is None:
                    msg = f"API key: {api_key} not found in cache, fetching from db"
                    LOGGER.info(msg)
                    api_key_obj = ApiKey.objects.get(identifier=api_key)
                    cache.set(api_key, api_key_obj, timeout=60 * 60 * 24)
                    # cache the api_key object for a day
                else:
                    msg = f"API key {api_key_obj} found in cache, not fetching from db"
                    LOGGER.info(msg)
                if api_key_obj.active:
                    return
                msg = f"returning invalid stp api key response: api key not active"
                LOGGER.info(msg)
                raise AuthenticationFailed(self.message)
            except ValueError as e:
                raise AuthenticationFailed(self.message) from e
            except ApiKey.DoesNotExist as e:
                raise AuthenticationFailed(self.message) from e
        else:
            raise AuthenticationFailed(self.message)

    def authenticate_header(self, request):
        return self.message
