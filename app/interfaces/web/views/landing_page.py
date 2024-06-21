from django.views import generic as generic_views


class LandingPage(generic_views.TemplateView):
    """View for API landing page."""

    template_name = "web/landing_page.html"
