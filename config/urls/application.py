from django.urls import include
from django.urls import path
from rest_framework_simplejwt import views as jwt_views

from app.interfaces.api.viewsets.users import LoginView

urlpatterns = [
    path("", include("app.interfaces.web.urls")),
    path("login/", LoginView.as_view(), name="login"),
    path("login/refresh/", jwt_views.TokenRefreshView.as_view(), name="login_refresh"),
    path("logout/", jwt_views.TokenBlacklistView.as_view(), name="token_blacklist"),
    path("api-auth/", include("rest_framework.urls")),
    path("v1/", include("app.interfaces.api.routers.v1")),
    path("spribe/", include("app.interfaces.api.routers.spribe")),
    path("stp/", include("app.interfaces.api.routers.stp")),
    path("gal/", include("app.interfaces.api.routers.galaxy")),
    path("saf/", include("app.interfaces.api.routers.safaricom")),
    path("bonus/", include("app.interfaces.api.routers.bonus")),
]
