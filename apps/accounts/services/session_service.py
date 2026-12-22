import logging

from django.utils import timezone

from apps.accounts.models import UserSession
from apps.accounts.services.jwt_service import JWTService

logger = logging.getLogger(__name__)


class SessionService:
    """Manages multi-device JWT sessions stored in user_sessions."""

    @staticmethod
    def _extract_ip(request):
        forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR") or None

    @staticmethod
    def create(*, user, request, access_jti, refresh_jti, refresh_token):
        return UserSession.objects.create(
            user_id=user.id,
            panel=user.panel,
            access_jti=access_jti,
            refresh_jti=refresh_jti,
            refresh_token=refresh_token,
            ip_address=SessionService._extract_ip(request),
            user_agent=request.META.get("HTTP_USER_AGENT", ""),
            is_active=True,
        )

    @staticmethod
    def has_active_session(*, user_id, panel) -> bool:
        return UserSession.objects.filter(
            user_id=user_id,
            panel=panel,
            is_active=True,
        ).exists()

    @staticmethod
    def sync_login_flag(*, user) -> None:
        is_logged_in = SessionService.has_active_session(
            user_id=user.id,
            panel=user.panel,
        )
        if user.is_login != is_logged_in:
            type(user).objects.filter(pk=user.pk).update(is_login=is_logged_in)

    @staticmethod
    def invalidate_all_sessions(*, user) -> int:
        active_sessions = UserSession.objects.filter(
            user_id=user.id,
            panel=user.panel,
            is_active=True,
        )

        for session in active_sessions:
            if session.refresh_token:
                JWTService.blacklist_refresh_token(session.refresh_token)

        deactivated = active_sessions.update(
            is_active=False,
            last_activity=timezone.now(),
        )
        type(user).objects.filter(pk=user.pk).update(is_login=False)
        return deactivated
