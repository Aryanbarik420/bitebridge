import logging

from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken

from apps.accounts.models import UserSession
from apps.accounts.providers import ProviderFactory
from apps.accounts.services.session_service import SessionService

logger = logging.getLogger(__name__)


class CustomJWTAuthentication(JWTAuthentication):
    """Validates JWT tokens against panel providers and active user_sessions."""

    def get_user(self, validated_token):
        user_id = validated_token.get("user_id")
        panel = validated_token.get("panel")
        jti = str(validated_token.get("jti", ""))

        if not user_id:
            raise InvalidToken("Token has no user_id.")
        if not panel:
            raise InvalidToken("Token has no panel.")
        if not jti:
            raise InvalidToken("Token has no jti.")

        try:
            provider = ProviderFactory.get_provider(panel)
        except Exception:
            raise InvalidToken("Invalid token panel.")

        user = provider.get_user(user_id)
        if user is None:
            raise InvalidToken("User not found or inactive.")

        active_session = UserSession.objects.filter(
            user_id=user.id,
            panel=panel,
            access_jti=jti,
            is_active=True,
        ).first()

        if not active_session:
            logger.warning(
                "No active session found for %s:%s with access_jti=%s.",
                panel,
                user.id,
                jti,
            )
            SessionService.sync_login_flag(user=user)
            raise AuthenticationFailed(
                "Session is inactive or has been logged out. Please login again."
            )

        if not user.is_login:
            type(user).objects.filter(pk=user.pk).update(is_login=True)
            user.is_login = True

        active_session.last_activity = timezone.now()
        active_session.save(update_fields=["last_activity"])

        return user
