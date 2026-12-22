from django.db import transaction
from django.db.models import Q

from apps.accounts.services.session_service import SessionService
from core.exceptions import NotFoundException


class AccountService:
    """Shared CRUD service for concrete BaseAccount models (Customer, Vendor, Delivery)."""

    @staticmethod
    def list_accounts(model, *, params=None):
        qs = model.objects.filter(is_delete=False).order_by("-created_at")
        if not params:
            return qs

        is_active = params.get("is_active")
        if is_active is not None:
            if is_active.lower() == "true":
                qs = qs.filter(is_active=True)
            elif is_active.lower() == "false":
                qs = qs.filter(is_active=False)

        is_approved = params.get("is_approved")
        if is_approved is not None and hasattr(model, "is_approved"):
            if is_approved.lower() == "true":
                qs = qs.filter(is_approved=True)
            elif is_approved.lower() == "false":
                qs = qs.filter(is_approved=False)

        search = (params.get("search") or "").strip()
        if search:
            q = (
                Q(full_name__icontains=search)
                | Q(email__icontains=search)
                | Q(phone__icontains=search)
            )
            if hasattr(model, "restaurant_name"):
                q |= Q(restaurant_name__icontains=search)
            qs = qs.filter(q)

        return qs

    @staticmethod
    def get_account(model, pk):
        obj = model.objects.filter(pk=pk, is_delete=False).first()
        if obj is None:
            raise NotFoundException(message="Account not found.")
        return obj

    @staticmethod
    def update_account(obj, *, validated_data: dict, allowed_fields: set):
        update_fields = []
        for field, value in validated_data.items():
            if field in allowed_fields:
                setattr(obj, field, value)
                update_fields.append(field)

        if update_fields:
            obj.save(update_fields=[*update_fields, "updated_at"])

        return obj

    @staticmethod
    @transaction.atomic
    def soft_delete(obj):
        obj.is_delete = True
        obj.is_active = False
        obj.is_login = False
        obj.save(update_fields=["is_delete", "is_active", "is_login", "updated_at"])
        SessionService.invalidate_all_sessions(user=obj)
        return obj

    @staticmethod
    @transaction.atomic
    def set_active(obj, *, is_active: bool):
        obj.is_active = is_active
        obj.save(update_fields=["is_active", "updated_at"])
        if not is_active:
            SessionService.invalidate_all_sessions(user=obj)
        return obj

    @staticmethod
    def set_approved(obj, *, is_approved: bool):
        obj.is_approved = is_approved
        obj.save(update_fields=["is_approved", "updated_at"])
        return obj
