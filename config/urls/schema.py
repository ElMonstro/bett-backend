from django.urls import path
from drf_spectacular import views as schema_views

urlpatterns = [
    path("schema/", schema_views.SpectacularAPIView.as_view(), name="schema"),
    path(
        "schema/swagger/",
        schema_views.SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger",
    ),
    path(
        "schema/redoc/",
        schema_views.SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),
]
