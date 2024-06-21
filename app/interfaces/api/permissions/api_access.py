from rest_framework import permissions


class APIAccessPermission(permissions.BasePermission):
    message = "Adding customers not allowed."

    def has_permission(self, request, view):
        """Allow only users with API access to see API docs."""
        return request.user.is_authenticated and request.user.has_api_access
