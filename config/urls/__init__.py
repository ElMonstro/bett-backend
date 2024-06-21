import itertools

from . import application
from . import debug
from . import django
from . import schema
from . import static

urlpatterns = list(
    itertools.chain(
        django.urlpatterns,
        application.urlpatterns,
        static.urlpatterns,
        debug.urlpatterns,
        schema.urlpatterns,
    ),
)
