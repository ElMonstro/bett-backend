import tenacity
from django.conf import settings
from requests import exceptions as requests_exceptions
from requests import request
from rest_framework import status

from app.application.utils.loggers.standard import AppLogger

LOGGER = AppLogger(__name__)


class AppRequestFactory:
    """A factory for creating HTTP request objects with predefined settings.

    This class simplifies the process of creating requests with specific
    configurations, such as content type, security options, and custom headers.

    Attributes:
        headers (dict, optional): A dictionary of HTTP headers to include in the request.
        secure (bool): A flag indicating whether the request should be treated as secure.
            Secure requests typically use the HTTPS protocol. Defaults to False.
        content_type (str): The content type of the request. This is used to set the
            'Content-Type' header of the request. Defaults to 'JSON',

    Example:
        >>> factory = RequestFactory(secure=True, headers={'Authorization': 'Bearer TOKEN'})
        >>> request = factory.post('/api/data', data={'key': 'value'})
        # This creates a secure HTTP POST request with custom headers and data.
    """

    _CONTENT_TYPE = "application/json"
    CONNECT_TIMEOUT = settings.REQUESTS_CONNECT_TIMEOUT
    READ_TIMEOUT = settings.REQUESTS_READ_TIMEOUT
    RETRY_ATTEMPTS = 6
    JITTER = 4
    MAXIMUM_WAIT_TIME = 8
    INITIAL_WAIT_TIME = 2

    def __init__(
        self,
        *,
        content_type=None,
        secure=False,
        headers=None,
        retry=True,
    ) -> None:
        """Initialize common attributes in the class"""
        self.headers = headers
        self.secure = secure
        self.content_type = content_type or self._CONTENT_TYPE
        self._retry = retry

    def post(self, path, data=None, json=None, **extra):
        """Sends a POST request."""
        extra.setdefault("headers", self.headers)
        extra.setdefault("verify", self.secure)

        return self.process(method="post", path=path, data=data, json=json, **extra)

    def process(self, method, path, *, params=None, json=None, **kwargs):
        """Constructs and sends a :class:`Request <Request>`.

        Args:
            method (str): method: ``GET``, ``OPTIONS``, ``HEAD``, ``POST``, ``PUT``,
              ``PATCH``, or ``DELETE`
            path (str): URL path
            params (str, optional): Dictionary, list of tuples or bytes to send in the
              query string. Defaults to None.
            json (str, optional): A JSON serializable Python object to send in the body.
              Defaults to None.
        """
        handler = self.request_with_exponential_backoff if self._retry else self.request
        return handler(method, path, params=params, json=json, **kwargs)

    def request(self, method, path, **kwargs):
        """Make request with given method, path and arguments."""
        kwargs.setdefault("timeout", (self.CONNECT_TIMEOUT, self.READ_TIMEOUT))
        kwargs.setdefault("allow_redirects", False)
        _request_metadata = [method, path, kwargs]

        try:
            response = request(method, path, **kwargs)

            if status.is_server_error(response.status_code):
                return response

            response.raise_for_status()
        except requests_exceptions.HTTPError as exc:
            msg = str(exc)
            LOGGER.exception(msg)
            return response
        except requests_exceptions.ConnectionError as exc:
            msg = (
                "Error while connecting to request %s. Error %s",
                _request_metadata,
                exc,
            )
            LOGGER.exception(msg)
        except requests_exceptions.Timeout as exc:
            msg = "Request timed out after %s seconds: %s", _request_metadata, exc
            LOGGER.exception(msg)
        except requests_exceptions.RequestException as exc:
            msg = "Request %s failed on error: %s", _request_metadata, exc
            LOGGER.exception(msg)
        except Exception:
            # Catching unexpected exceptions that are not related to requests
            msg = (
                "An unexpected error occurred while processing request %s",
                _request_metadata,
            )
            LOGGER.exception(msg)
        else:
            return response

    def request_with_exponential_backoff(
        self,
        method,
        path,
        *,
        params=None,
        json=None,
        **kwargs,
    ):
        """Wraps request and calls it with exponential backoff."""

        def is_500_error(value):
            """Retry if response status code is 500 server error."""
            return status.is_server_error(value.status_code)

        def log_response(retry_state):
            """Return the result of the last call attempt"""
            response = retry_state.outcome.result()
            retry_count = retry_state.attempt_number
            message = (
                f"Request failed after {retry_count} retries. "
                f"With status code: {response.status_code}."
            )
            LOGGER.error(message)
            return retry_state.outcome.result()

        handler = tenacity.retry(
            retry=tenacity.retry_if_result(is_500_error),
            wait=tenacity.wait_exponential_jitter(
                initial=self.INITIAL_WAIT_TIME,
                max=self.MAXIMUM_WAIT_TIME,
                jitter=self.JITTER,
            ),
            stop=tenacity.stop_after_attempt(self.RETRY_ATTEMPTS),
            retry_error_callback=log_response,
        )(self.request)

        return handler(
            method,
            path,
            params=params,
            json=json,
            **kwargs,
        )
