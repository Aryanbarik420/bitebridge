import logging

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import UserSession
from apps.accounts.providers import ProviderFactory
from apps.accounts.services.jwt_service import JWTService
from apps.accounts.services.session_service import SessionService
from core.exceptions import AuthenticationException

logger = logging.getLogger(__name__)


class LogoutService:
    @transaction.atomic
    def logout(self, *, user, refresh_token: str | None) -> None:
        if not refresh_token:
            return

        try:
            token = JWTService.decode_refresh_token(refresh_token)
        except AuthenticationException:
            logger.info("Invalid or expired refresh token supplied during logout.")
            return

        user_id = token.get("user_id")
        panel = token.get("panel")
        refresh_jti = str(token.get("jti"))

        session = UserSession.objects.filter(
            user_id=user_id,
            panel=panel,
            refresh_jti=refresh_jti,
            is_active=True,
        ).first()

        if session:
            session.is_active = False
            session.last_activity = timezone.now()
            session.save(update_fields=["is_active", "last_activity", "updated_at"])

        JWTService.blacklist_refresh_token(refresh_token)

        target_user = user if (user and user.is_authenticated) else None
        if target_user is None and user_id and panel:
            try:
                target_user = ProviderFactory.get_provider(panel).get_user(user_id)
            except Exception:
                target_user = None

        if target_user is not None:
            SessionService.sync_login_flag(user=target_user)
