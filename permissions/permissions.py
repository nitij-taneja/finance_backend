"""
Permissions App - ReBAC-style permission classes.

Instead of flat RBAC (role → permission list), we model permissions as
*relationships between a user and a resource* based on role + ownership.

Structure:
  - BaseRolePermission  → checks user.role
  - IsAdminUser         → only admins
  - IsAnalystOrAbove    → analysts + admins
  - IsAnyAuthenticatedUser → all logged-in users (viewers too)
  - IsOwnerOrAdmin      → resource-level: must own the object OR be admin
  - CanManageUsers      → admin only for user management
  - CanWriteFinance     → admin only for CUD on finance records
  - CanReadFinance      → analyst + admin for filtered reads
"""

from rest_framework.permissions import BasePermission
from users.models import UserRole


class IsAdminUser(BasePermission):
    """Only Admin role can proceed."""
    message = 'You must be an Admin to perform this action.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
            and request.user.role == UserRole.ADMIN
        )


class IsAnalystOrAbove(BasePermission):
    """Analyst and Admin can proceed."""
    message = 'You need at least Analyst access for this action.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
            and request.user.role in (UserRole.ANALYST, UserRole.ADMIN)
        )


class IsAnyAuthenticatedUser(BasePermission):
    """Any active authenticated user (Viewer, Analyst, Admin)."""
    message = 'Authentication required.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
        )


class IsOwnerOrAdmin(BasePermission):
    """
    Object-level permission.
    Grants access if the user owns the object (obj.created_by == request.user)
    OR the user is an Admin.

    This is the ReBAC piece: relationship (ownership) determines access.
    """
    message = 'You do not have permission to access this resource.'

    def has_object_permission(self, request, view, obj):
        if not (request.user and request.user.is_authenticated and request.user.is_active):
            return False
        if request.user.role == UserRole.ADMIN:
            return True
        owner_field = getattr(obj, 'created_by', None) or getattr(obj, 'owner', None)
        return owner_field == request.user


class CanManageUsers(BasePermission):
    """Admin-only: create/update/deactivate users."""
    message = 'Only Admins can manage users.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
            and request.user.role == UserRole.ADMIN
        )


class CanWriteFinance(BasePermission):
    """
    Write access to finance records.
    Admin → full CUD.
    Analyst / Viewer → read-only (handled at view level by combining with safe methods).
    """
    message = 'Only Admins can create, update, or delete financial records.'

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated and request.user.is_active):
            return False
        from rest_framework.permissions import SAFE_METHODS
        if request.method in SAFE_METHODS:
            # reads allowed for analyst+admin; viewer gets list/retrieve
            return request.user.role in (UserRole.VIEWER, UserRole.ANALYST, UserRole.ADMIN)
        # writes: admin only
        return request.user.role == UserRole.ADMIN


class CanReadDashboard(BasePermission):
    """
    Dashboard/summary endpoints.
    Analyst and Admin can see detailed summaries.
    Viewer can see basic totals only (enforced at view level via role check).
    """
    message = 'Authentication required to view the dashboard.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
        )
