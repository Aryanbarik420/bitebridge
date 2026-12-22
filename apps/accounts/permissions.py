from rest_framework.permissions import BasePermission

from core.constants.panels import Panel


class PanelPermission(BasePermission):
    """Allows access only to authenticated users matching view.PANEL or view.ALLOWED_PANELS."""

    message = "You are not allowed to access this panel."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False

        user_panel = getattr(user, "panel", None)
        allowed_panels = getattr(view, "ALLOWED_PANELS", None)
        if allowed_panels is not None:
            return user_panel in allowed_panels

        panel = getattr(view, "PANEL", None)
        if panel is None:
            return True

        return user_panel == panel


class IsCustomer(BasePermission):
    message = "Customer access required."

    def has_permission(self, request, view):
        return (
            bool(request.user and request.user.is_authenticated)
            and getattr(request.user, "panel", None) == Panel.CUSTOMER
        )


class IsVendor(BasePermission):
    message = "Vendor access required."

    def has_permission(self, request, view):
        return (
            bool(request.user and request.user.is_authenticated)
            and getattr(request.user, "panel", None) == Panel.VENDOR
        )


class IsApprovedVendor(IsVendor):
    message = "Your restaurant account is pending approval."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and bool(
            getattr(request.user, "is_approved", False)
        )


class IsDeliveryPartner(BasePermission):
    message = "Delivery partner access required."

    def has_permission(self, request, view):
        return (
            bool(request.user and request.user.is_authenticated)
            and getattr(request.user, "panel", None) == Panel.DELIVERY
        )


class IsApprovedDeliveryPartner(IsDeliveryPartner):
    message = "Your delivery partner account is pending approval."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and bool(
            getattr(request.user, "is_approved", False)
        )


class IsAdminPanel(BasePermission):
    message = "Admin access required."

    def has_permission(self, request, view):
        return (
            bool(request.user and request.user.is_authenticated)
            and getattr(request.user, "panel", None) == Panel.ADMIN
        )
