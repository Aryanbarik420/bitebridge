from django.db import transaction
from django.utils import timezone

from apps.accounts.providers import ProviderFactory
from apps.accounts.services.captcha_service import CaptchaService
from apps.accounts.services.jwt_service import JWTService
from apps.accounts.services.session_service import SessionService
from core.exceptions import AuthenticationException


class LoginService:
    @transaction.atomic
    def login(self, *, dto, request) -> dict:
        # 1. Validate CAPTCHA
        CaptchaService().validate(
            captcha_id=dto.captcha_id,
            captcha=dto.captcha,
        )

        # 2. Authenticate against panel-specific table
        provider = ProviderFactory.get_provider(dto.panel)
        user = provider.authenticate(dto.identifier, dto.password)

        if user is None:
            raise AuthenticationException(message="Invalid email/phone or password.")

        # 3. Check account status after verifying password
        if not user.is_active:
            raise AuthenticationException(message="Your account is inactive.")

        # 4. Generate JWT pair
        tokens = JWTService.generate_tokens(user=user, panel=user.panel)

        # 5. Record session (multi-device friendly)
        SessionService.create(
            user=user,
            request=request,
            access_jti=tokens["access_jti"],
            refresh_jti=tokens["refresh_jti"],
            refresh_token=tokens["refresh"],
        )

        # 6. Update login status
        user.is_login = True
        user.last_login_at = timezone.now()
        user.save(update_fields=["is_login", "last_login_at"])

        return {
            "user": user,
            "tokens": {
                "access": tokens["access"],
                "refresh": tokens["refresh"],
            },
        }
