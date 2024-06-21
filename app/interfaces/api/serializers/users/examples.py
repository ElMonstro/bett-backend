from drf_spectacular.utils import OpenApiExample
from rest_framework import status

user_registration_ok_response_example = OpenApiExample(
    "User Registration Success Example",
    value={
        "id": "497f6eca-6276-4993-bfeb-53cbbbba6f08",
        "username": "+25*****",
        "phone_number": "+25****",
        "roles": [{"name": "PLAYER-ROLE"}],
    },
    response_only=True,
    status_codes=[str(status.HTTP_201_CREATED)],
)
