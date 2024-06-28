from django.conf import settings
from django.urls import include
from django.urls import path
from rest_framework import routers

from app.interfaces.api.viewsets import galaxsys as galaxsys_viewsets

# Use SimpleRouter in production for cleaner URLs
if settings.DEBUG:
    router = routers.DefaultRouter(trailing_slash=False)
else:
    router = routers.SimpleRouter(trailing_slash=False)


router.register("", galaxsys_viewsets.GalaxyViewSet, basename="gal")

app_name = "gal"
urlpatterns = [
    path("", include(router.urls)),
]
