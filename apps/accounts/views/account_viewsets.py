from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated

from apps.accounts.dto import (
    CustomerRegisterDTO,
    DeliveryRegisterDTO,
    VendorRegisterDTO,
)
from apps.accounts.models import AppUser
from apps.accounts.permissions import IsAdminPanel
from apps.accounts.serializers import (
    CustomerRegisterSerializer,
    DeliveryRegisterSerializer,
    ProfileUpdateSerializer,
    VendorRegisterSerializer,
    serialize_account,
)
from apps.accounts.services import AccountService, RegistrationService
from apps.accounts.views.auth import set_refresh_cookie
from apps.accounts.views.profile import ALLOWED_UPDATE_FIELDS
from apps.delivery.models import DeliveryPartner
from apps.vendors.models import Restaurant
from core.constants.panels import Panel
from core.exceptions import PermissionException
from core.responses import ApiResponse
from core.utils import BaseViewSet


class BaseAccountViewSet(BaseViewSet):
    """
    Shared CRUD ViewSet for panel account tables:
      - POST   /             -> create (self-registration, AllowAny)
      - GET    /             -> list (Admin only)
      - GET    /{pk}/        -> retrieve (Admin or owner)
      - PATCH  /{pk}/        -> partial_update (Admin or owner)
      - DELETE /{pk}/        -> destroy / soft-delete (Admin or owner)
      - PATCH  /{pk}/toggle-active/ -> activate/deactivate (Admin only)
    """

    model = None
    panel = None
    register_serializer_class = None
    create_success_message = "Account registered successfully."
    account_service = AccountService()
    registration_service = RegistrationService()

    def get_permissions(self):
        if self.action == "create":
            return [AllowAny()]
        if self.action in ("list", "toggle_active", "approve"):
            return [IsAuthenticated(), IsAdminPanel()]
        return [IsAuthenticated()]

    def _ensure_owner_or_admin(self, request, obj):
        user = request.user
        is_admin = getattr(user, "panel", None) == Panel.ADMIN
        is_owner = getattr(user, "panel", None) == obj.panel and user.id == obj.id
        if not (is_admin or is_owner):
            raise PermissionException(message="You do not have permission to access this account.")

    def list(self, request):
        queryset = self.account_service.list_accounts(
            self.model,
            params=request.query_params,
        )
        data = [serialize_account(obj) for obj in queryset]
        return ApiResponse.success(
            message="Accounts fetched successfully.",
            data=data,
        )

    def retrieve(self, request, pk=None):
        obj = self.account_service.get_account(self.model, pk)
        self._ensure_owner_or_admin(request, obj)
        return ApiResponse.success(
            message="Account fetched successfully.",
            data=serialize_account(obj),
        )

    def partial_update(self, request, pk=None):
        obj = self.account_service.get_account(self.model, pk)
        self._ensure_owner_or_admin(request, obj)

        serializer = ProfileUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        allowed = ALLOWED_UPDATE_FIELDS.get(obj.panel, {"full_name"})
        self.account_service.update_account(
            obj,
            validated_data=serializer.validated_data,
            allowed_fields=allowed,
        )

        return ApiResponse.success(
            message="Account updated successfully.",
            data=serialize_account(obj),
        )

    def destroy(self, request, pk=None):
        obj = self.account_service.get_account(self.model, pk)
        self._ensure_owner_or_admin(request, obj)

        self.account_service.soft_delete(obj)
        return ApiResponse.success(
            message="Account deleted successfully.",
        )

    @action(detail=True, methods=["patch"], url_path="toggle-active")
    def toggle_active(self, request, pk=None):
        obj = self.account_service.get_account(self.model, pk)

        if "is_active" in request.data:
            new_state = bool(request.data["is_active"])
        else:
            new_state = not obj.is_active

        self.account_service.set_active(obj, is_active=new_state)
        status_label = "activated" if new_state else "deactivated"
        return ApiResponse.success(
            message=f"Account {status_label} successfully.",
            data=serialize_account(obj),
        )


class ApprovalAccountMixin:
    """Adds admin approval endpoint for Vendor and DeliveryPartner ViewSets."""

    @action(detail=True, methods=["patch"], url_path="approve")
    def approve(self, request, pk=None):
        obj = self.account_service.get_account(self.model, pk)

        if "is_approved" in request.data:
            new_state = bool(request.data["is_approved"])
        else:
            new_state = not obj.is_approved

        self.account_service.set_approved(obj, is_approved=new_state)
        status_label = "approved" if new_state else "unapproved"
        return ApiResponse.success(
            message=f"Account {status_label} successfully.",
            data=serialize_account(obj),
        )


class CustomerViewSet(BaseAccountViewSet):
    """CRUD ViewSet for customer accounts (/api/auth/customers/)."""

    model = AppUser
    panel = Panel.CUSTOMER
    register_serializer_class = CustomerRegisterSerializer
    create_success_message = "Customer registered successfully."

    def create(self, request):
        serializer = self.register_serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        dto = CustomerRegisterDTO(
            full_name=serializer.validated_data["full_name"],
            email=serializer.validated_data["email"],
            phone=serializer.validated_data["phone"],
            password=serializer.validated_data["password"],
        )

        result = self.registration_service.register_customer(dto=dto, request=request)
        response = ApiResponse.success(
            message=self.create_success_message,
            data={
                "user": serialize_account(result["user"]),
                "access": result["tokens"]["access"],
            },
            status_code=status.HTTP_201_CREATED,
        )
        return set_refresh_cookie(response, result["tokens"]["refresh"])


class VendorViewSet(ApprovalAccountMixin, BaseAccountViewSet):
    """CRUD ViewSet for restaurant vendor accounts (/api/auth/vendors/)."""

    model = Restaurant
    panel = Panel.VENDOR
    register_serializer_class = VendorRegisterSerializer
    create_success_message = "Vendor registered successfully. Account is pending approval."

    def create(self, request):
        serializer = self.register_serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        dto = VendorRegisterDTO(
            full_name=serializer.validated_data["full_name"],
            email=serializer.validated_data["email"],
            phone=serializer.validated_data["phone"],
            password=serializer.validated_data["password"],
            restaurant_name=serializer.validated_data["restaurant_name"],
            description=serializer.validated_data["description"],
            address_line=serializer.validated_data["address_line"],
            city=serializer.validated_data["city"],
            pincode=serializer.validated_data["pincode"],
            latitude=serializer.validated_data["latitude"],
            longitude=serializer.validated_data["longitude"],
        )

        result = self.registration_service.register_vendor(dto=dto, request=request)
        response = ApiResponse.success(
            message=self.create_success_message,
            data={
                "user": serialize_account(result["user"]),
                "access": result["tokens"]["access"],
            },
            status_code=status.HTTP_201_CREATED,
        )
        return set_refresh_cookie(response, result["tokens"]["refresh"])


class DeliveryPartnerViewSet(ApprovalAccountMixin, BaseAccountViewSet):
    """CRUD ViewSet for delivery partner accounts (/api/auth/delivery-partners/)."""

    model = DeliveryPartner
    panel = Panel.DELIVERY
    register_serializer_class = DeliveryRegisterSerializer
    create_success_message = (
        "Delivery partner registered successfully. Account is pending approval."
    )

    def create(self, request):
        serializer = self.register_serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        dto = DeliveryRegisterDTO(
            full_name=serializer.validated_data["full_name"],
            email=serializer.validated_data["email"],
            phone=serializer.validated_data["phone"],
            password=serializer.validated_data["password"],
            vehicle_type=serializer.validated_data["vehicle_type"],
            vehicle_registration=serializer.validated_data["vehicle_registration"],
            license_number=serializer.validated_data["license_number"],
        )

        result = self.registration_service.register_delivery(dto=dto, request=request)
        response = ApiResponse.success(
            message=self.create_success_message,
            data={
                "user": serialize_account(result["user"]),
                "access": result["tokens"]["access"],
            },
            status_code=status.HTTP_201_CREATED,
        )
        return set_refresh_cookie(response, result["tokens"]["refresh"])
