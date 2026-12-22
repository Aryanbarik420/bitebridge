from django.db import transaction
from django.utils import timezone

from apps.accounts.models import AppUser
from apps.accounts.services.jwt_service import JWTService
from apps.accounts.services.session_service import SessionService
from apps.delivery.models import DeliveryPartner
from apps.vendors.models import Restaurant
from core.exceptions import ConflictException


class RegistrationService:
    """Self-registration flows for customer, vendor, and delivery partner accounts."""

    @staticmethod
    def _ensure_unique(model, *, email: str, phone: str, vehicle_registration=None):
        if model.objects.filter(email__iexact=email).exists():
            raise ConflictException(
                message="An account with this email already exists.",
                errors={"email": ["This email is already registered."]},
            )
        if model.objects.filter(phone=phone).exists():
            raise ConflictException(
                message="An account with this phone number already exists.",
                errors={"phone": ["This phone number is already registered."]},
            )
        if (
            vehicle_registration
            and model.objects.filter(
                vehicle_registration__iexact=vehicle_registration
            ).exists()
        ):
            raise ConflictException(
                message="This vehicle registration is already registered.",
                errors={
                    "vehicle_registration": [
                        "This vehicle registration is already registered."
                    ]
                },
            )

    @staticmethod
    def _issue_session(user, request) -> dict:
        tokens = JWTService.generate_tokens(user=user, panel=user.panel)
        SessionService.create(
            user=user,
            request=request,
            access_jti=tokens["access_jti"],
            refresh_jti=tokens["refresh_jti"],
            refresh_token=tokens["refresh"],
        )
        return {
            "user": user,
            "tokens": {
                "access": tokens["access"],
                "refresh": tokens["refresh"],
            },
        }

    @transaction.atomic
    def register_customer(self, *, dto, request) -> dict:
        email = dto.email.strip().lower()
        phone = dto.phone.strip()
        self._ensure_unique(AppUser, email=email, phone=phone)

        user = AppUser(
            full_name=dto.full_name.strip(),
            email=email,
            phone=phone,
            is_active=True,
            is_verified=False,
            is_login=True,
            last_login_at=timezone.now(),
        )
        user.set_password(dto.password)
        user.save()

        return self._issue_session(user, request)

    @transaction.atomic
    def register_vendor(self, *, dto, request) -> dict:
        email = dto.email.strip().lower()
        phone = dto.phone.strip()
        self._ensure_unique(Restaurant, email=email, phone=phone)

        user = Restaurant(
            full_name=dto.full_name.strip(),
            email=email,
            phone=phone,
            restaurant_name=dto.restaurant_name.strip(),
            description=(dto.description or "").strip(),
            address_line=dto.address_line.strip(),
            city=dto.city.strip(),
            pincode=dto.pincode.strip(),
            latitude=dto.latitude,
            longitude=dto.longitude,
            is_active=True,
            is_verified=False,
            is_approved=False,
            is_open=False,
            is_login=True,
            last_login_at=timezone.now(),
        )
        user.set_password(dto.password)
        user.save()

        return self._issue_session(user, request)

    @transaction.atomic
    def register_delivery(self, *, dto, request) -> dict:
        email = dto.email.strip().lower()
        phone = dto.phone.strip()
        vehicle_registration = (
            dto.vehicle_registration.strip() if dto.vehicle_registration else None
        )
        self._ensure_unique(
            DeliveryPartner,
            email=email,
            phone=phone,
            vehicle_registration=vehicle_registration,
        )

        user = DeliveryPartner(
            full_name=dto.full_name.strip(),
            email=email,
            phone=phone,
            vehicle_type=(dto.vehicle_type or "").strip(),
            vehicle_registration=vehicle_registration,
            license_number=(dto.license_number or "").strip(),
            is_active=True,
            is_verified=False,
            is_approved=False,
            is_available=False,
            is_login=True,
            last_login_at=timezone.now(),
        )
        user.set_password(dto.password)
        user.save()

        return self._issue_session(user, request)
