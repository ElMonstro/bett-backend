from django.conf import settings
from rest_framework import routers as rest_framework_routers

from app.interfaces.api.viewsets import otps as otp_viewsets
from app.interfaces.api.viewsets import users as user_viewsets

if settings.DEBUG:
    router = rest_framework_routers.DefaultRouter()
else:
    router = rest_framework_routers.SimpleRouter()

router.register("users", user_viewsets.User, basename="users")
router.register("otps", otp_viewsets.OTPToken, basename="otps")

app_name = "apiv1"
urlpatterns = router.urls
