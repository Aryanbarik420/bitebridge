import logging

from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from core.exceptions import AuthenticationException

logger = logging.getLogger(__name__)


class JWTService:
    """Handles JWT generation, rotation, and blacklisting for multi-panel users."""

    @staticmethod
    def generate_tokens(user, panel: str) -> dict:
        refresh = RefreshToken()
        refresh["user_id"] = user.id
        refresh["uuid"] = str(user.uuid)
        refresh["email"] = user.email
        refresh["panel"] = panel

        access = refresh.access_token

        return {
            "access": str(access),
            "refresh": str(refresh),
            "access_jti": str(access["jti"]),
            "refresh_jti": str(refresh["jti"]),
        }

    @staticmethod
    def decode_refresh_token(refresh_token: str) -> RefreshToken:
        try:
            return RefreshToken(refresh_token)
        except TokenError:
            raise AuthenticationException(message="Invalid or expired refresh token.")

    @staticmethod
    def rotate_refresh_token(old_refresh: RefreshToken) -> dict:
        """Issue a new refresh/access token pair and blacklist the old refresh token."""
        new_refresh = RefreshToken()
        new_refresh["user_id"] = old_refresh.get("user_id")
        new_refresh["uuid"] = old_refresh.get("uuid")
        new_refresh["email"] = old_refresh.get("email")
        new_refresh["panel"] = old_refresh.get("panel")

        try:
            old_refresh.blacklist()
        except Exception as exc:
            logger.warning("Could not blacklist rotated refresh token: %s", exc)

        access_token = new_refresh.access_token

        return {
            "access": str(access_token),
            "refresh": str(new_refresh),
            "access_jti": str(access_token["jti"]),
            "refresh_jti": str(new_refresh["jti"]),
        }

    @staticmethod
    def blacklist_refresh_token(refresh_token: str) -> bool:
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
            return True
        except TokenError:
            logger.info("Attempted to blacklist invalid or expired refresh token.")
            return False
