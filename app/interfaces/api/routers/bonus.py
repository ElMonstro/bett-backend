from django.conf import settings
from django.urls import include
from django.urls import path
from rest_framework import routers

from app.interfaces.api.viewsets import bonus as bonus_viewsets

# Use SimpleRouter in production for cleaner URLs
RouterClass = routers.SimpleRouter if not settings.DEBUG else routers.DefaultRouter
router = RouterClass(trailing_slash=False)

# Register your viewsets
router.register("", bonus_viewsets.BonusViewSet, basename="bonus")

app_name = "bonus"
urlpatterns = [
    path("", include(router.urls)),
]
