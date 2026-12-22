from django.contrib.auth.hashers import make_password
from django.db import transaction

from apps.accounts.services.session_service import SessionService
from core.exceptions import ValidationException


class ChangePasswordService:
    """Changes user password and invalidates all active sessions across devices."""

    @transaction.atomic
    def change_password(
        self,
        *,
        user,
        current_password: str,
        new_password: str,
    ) -> bool:
        if not user.check_password(current_password):
            raise ValidationException(
                message="Current password is incorrect.",
                errors={"current_password": ["Current password is incorrect."]},
            )

        if current_password == new_password:
            raise ValidationException(
                message="New password must be different from current password.",
                errors={
                    "new_password": [
                        "New password must be different from current password."
                    ]
                },
            )

        type(user).objects.filter(pk=user.pk).update(
            password_hash=make_password(new_password),
            is_login=False,
        )

        SessionService.invalidate_all_sessions(user=user)
        return True
