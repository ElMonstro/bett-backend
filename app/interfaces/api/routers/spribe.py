from django.conf import settings
from rest_framework import routers as rest_framework_routers

from app.interfaces.api.viewsets import spribe as spribe_viewsets

if settings.DEBUG:
    router = rest_framework_routers.DefaultRouter(trailing_slash=False)
else:
    router = rest_framework_routers.SimpleRouter(trailing_slash=False)

router.register("", spribe_viewsets.Spribe, basename="spribe")

app_name = "spribe"
urlpatterns = router.urls
