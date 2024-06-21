from unittest.mock import MagicMock, patch

import pytest

from app.application.services.sms.bulk import BulkSMSService


@pytest.fixture(autouse=True)
def use_dummy_cache_backend(settings):
    settings.CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        }
    }


@pytest.fixture(autouse=True)
def tenacity_wait_time_mock_setup(request):
    if "disable_TenacityWait_mock" in request.keywords:
        yield
    else:
        with patch("tenacity.nap.time.sleep") as mock_sleep:
            mock_sleep = MagicMock()
            yield mock_sleep


@pytest.fixture(autouse=True)
def kmiservice_mock_setup(request):
    if "disable_KMISMSService_mock" in request.keywords:
        yield
    else:
        with patch.object(BulkSMSService, "process") as kmi_service_mock:
            kmi_service_mock.return_value = True
            yield kmi_service_mock
