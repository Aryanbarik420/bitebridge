from django.db import transaction
from django.utils import timezone

from apps.accounts.models import UserSession
from apps.accounts.providers import ProviderFactory
from apps.accounts.services.jwt_service import JWTService
from core.exceptions import AuthenticationException


class RefreshService:
    @transaction.atomic
    def refresh(self, *, refresh_token: str) -> dict:
        old_refresh = JWTService.decode_refresh_token(refresh_token)

        user_id = old_refresh.get("user_id")
        panel = old_refresh.get("panel")
        old_refresh_jti = str(old_refresh.get("jti"))

        if not user_id or not panel:
            raise AuthenticationException(message="Invalid refresh token payload.")

        # Ensure user still exists and is active
        provider = ProviderFactory.get_provider(panel)
        user = provider.get_user(user_id)
        if user is None:
            raise AuthenticationException(message="Account not found or inactive.")

        # Ensure the exact session for this refresh token is still active
        session = UserSession.objects.select_for_update().filter(
            user_id=user_id,
            panel=panel,
            refresh_jti=old_refresh_jti,
            is_active=True,
        ).first()

        if not session:
            raise AuthenticationException(
                message="Session is no longer active. Please login again."
            )

        # Rotate token pair and blacklist old refresh token
        tokens = JWTService.rotate_refresh_token(old_refresh)

        session.access_jti = tokens["access_jti"]
        session.refresh_jti = tokens["refresh_jti"]
        session.refresh_token = tokens["refresh"]
        session.last_activity = timezone.now()
        session.save(
            update_fields=[
                "access_jti",
                "refresh_jti",
                "refresh_token",
                "last_activity",
                "updated_at",
            ]
        )

        return tokens
