from django.urls import path

from app.interfaces.web import views as web_views

app_name = "web"
urlpatterns = [path("", web_views.LandingPage.as_view(), name="home")]
