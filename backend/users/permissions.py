from rest_framework.permissions import BasePermission

from .models import User


class IsAdmin(BasePermission):
    """Approved admins only: the role alone is not enough."""
    def has_permission(self, request, view):
        user = request.user
        return bool(user.is_authenticated and user.is_approved and user.role == User.Role.ADMIN)


class IsApproved(BasePermission):
    """Blocks access for accounts that haven't been approved yet."""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_approved


class _HasRole(BasePermission):
    """Base class: the user must be logged in, approved and have the given role."""
    role = None
    message = "You don't have the right role for this action."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user.is_authenticated and user.is_approved and user.role == self.role
        )


class IsCitizen(_HasRole):
    role = User.Role.CITIZEN


class IsCollector(_HasRole):
    role = User.Role.COLLECTOR


class IsBusiness(_HasRole):
    role = User.Role.BUSINESS


class IsFactory(_HasRole):
    role = User.Role.FACTORY


class IsBusinessOrFactory(BasePermission):
    message = "Only approved businesses and factories can do this."

    def has_permission(self, request, view):
        user = request.user
        return bool(user.is_authenticated and user.is_approved
                    and user.role in (User.Role.BUSINESS, User.Role.FACTORY))


class CanDeclareWaste(BasePermission):
    """Citizens and businesses produce waste; collectors, factories and admins don't."""
    message = "Only citizens and businesses can declare waste."

    def has_permission(self, request, view):
        user = request.user
        return bool(user.is_authenticated and user.is_approved and user.role in (User.Role.CITIZEN, User.Role.BUSINESS))
