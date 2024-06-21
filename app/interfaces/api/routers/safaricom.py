from django.conf import settings
from django.urls import include
from django.urls import path
from rest_framework import routers

from app.interfaces.api.viewsets import safaricom as safaricom_viewsets

# Use SimpleRouter in production for cleaner URLs
RouterClass = routers.SimpleRouter if not settings.DEBUG else routers.DefaultRouter
router = RouterClass(trailing_slash=False)

# Register your viewsets
router.register("", safaricom_viewsets.SafaricomViewSet, basename="saf")

app_name = "saf"
urlpatterns = [
    path("", include(router.urls)),
]
