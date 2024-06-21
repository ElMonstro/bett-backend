from unittest import TestCase
from unittest.mock import MagicMock, patch

import tenacity

from app.application.utils.request_factory import AppRequestFactory


class TestRequestFactory(TestCase):
    def setUp(self) -> None:
        super().setUp()
        self.factory = AppRequestFactory

    def test_post_method(self):
        with patch("app.application.utils.request_factory.request") as mock_request:
            json_response = {"success": True}
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = json_response
            mock_request.return_value = mock_response
            response = self.factory(retry=False).post("/", data={"test": "test data"})
            assert response.status_code == 200
            assert response.json() == json_response

    def test_post_method_with_retry(self):
        with patch("app.application.utils.request_factory.request") as mock_request:
            json_response = {"success": True}
            mock_response = MagicMock()
            mock_response.status_code = 500
            mock_response.json.return_value = json_response
            mock_request.return_value = mock_response
            factory = self.factory(retry=True)
            response = factory.post("/", data={"test": "test data"})
            assert mock_request.call_count == 6
            assert response.status_code == 500
            assert response.json() == json_response
