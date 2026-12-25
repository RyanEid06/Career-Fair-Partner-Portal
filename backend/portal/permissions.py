from django.conf import settings
from rest_framework.permissions import BasePermission

from .models import Access


def current_access(request):
    if (
        not request.user.is_authenticated
        or request.session.get("portal_role") != "partner"
    ):
        return None
    if not hasattr(request, "_portal_access"):
        request._portal_access = (
            Access.objects.select_related("company")
            .filter(
                user=request.user,
                active=True,
                company__active=True,
                accepted_at__isnull=False,
                generation=request.session.get("portal_access_version", -1),
            )
            .first()
        )
    return request._portal_access


def is_admin(request):
    if (
        not request.user.is_authenticated
        or not request.user.is_staff
        or request.session.get("portal_role") != "admin"
    ):
        return False
    provider = request.session.get("portal_provider")
    if provider == "demo":
        return settings.LOCAL and settings.MODE == "demo"
    return (
        provider == "entra"
        and settings.MODE == "entra"
        and request.session.get("portal_tid") == settings.ENTRA_TENANT_ID
        and request.session.get("portal_oid") in settings.ENTRA_ADMIN_OBJECT_IDS
    )


class PortalAccess(BasePermission):
    message = "This portal is for invited partners and authorized Career Office staff."

    def has_permission(self, request, view):
        return bool(is_admin(request) or current_access(request))


class AdminOnly(BasePermission):
    message = "Career Office access is required."

    def has_permission(self, request, view):
        return is_admin(request)
