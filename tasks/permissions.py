from rest_framework import permissions

class IsOwner(permissions.BasePermission):
    """Allow access only to object owners."""
    def has_object_permission(self, request, view, obj):
        return getattr(obj, 'owner', None) == request.user
