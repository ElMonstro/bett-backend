from django.conf import settings
from django.urls import include
from django.urls import path
from rest_framework import routers as rest_framework_routers

from app.interfaces.api.viewsets import stp as stp_viewsets

if settings.DEBUG:
    router = rest_framework_routers.DefaultRouter(trailing_slash=False)
    wallet_router = rest_framework_routers.DefaultRouter(trailing_slash=False)
else:
    router = rest_framework_routers.SimpleRouter(trailing_slash=False)
    wallet_router = rest_framework_routers.SimpleRouter(trailing_slash=False)

router.register("", stp_viewsets.Stp, basename="stp")
router.register(r"wallet", stp_viewsets.STPWallet, basename="stp-wallet")
app_name = "stp"
urlpatterns = [
    path("", include(router.urls)),
    path("", include(wallet_router.urls)),
]
