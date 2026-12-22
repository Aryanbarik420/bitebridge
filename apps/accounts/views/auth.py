from django.conf import settings
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from apps.accounts.dto import LoginDTO
from apps.accounts.serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    serialize_account,
)
from apps.accounts.services import (
    CaptchaService,
    ChangePasswordService,
    LoginService,
    LogoutService,
    RefreshService,
)
from core.responses import ApiResponse

REFRESH_COOKIE_NAME = "refresh_token"
REFRESH_COOKIE_PATH = "/api/auth/"


def set_refresh_cookie(response, refresh_token: str):
    refresh_lifetime = settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"]
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=not settings.DEBUG,
        samesite="Lax",
        max_age=int(refresh_lifetime.total_seconds()),
        path=REFRESH_COOKIE_PATH,
    )
    return response


def clear_refresh_cookie(response):
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=REFRESH_COOKIE_PATH,
    )
    return response


class CaptchaView(APIView):
    """GET /api/auth/captcha/ - Generate a new image CAPTCHA."""

    permission_classes = [AllowAny]
    captcha_service = CaptchaService()

    def get(self, request):
        return ApiResponse.success(
            message="Captcha generated successfully.",
            data=self.captcha_service.generate(),
        )


class LoginView(APIView):
    """
    GET  /api/auth/login/ - Generate CAPTCHA (matches reference project).
    POST /api/auth/login/ - Authenticate with email/phone, password, captcha, and panel.
    """

    permission_classes = [AllowAny]
    captcha_service = CaptchaService()
    login_service = LoginService()

    def get(self, request):
        return ApiResponse.success(
            message="Captcha generated successfully.",
            data=self.captcha_service.generate(),
        )

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        dto = LoginDTO(
            identifier=serializer.validated_data["identifier"],
            password=serializer.validated_data["password"],
            panel=serializer.validated_data["panel"],
            captcha_id=serializer.validated_data["captcha_id"],
            captcha=serializer.validated_data["captcha"],
        )

        result = self.login_service.login(dto=dto, request=request)
        user = result["user"]

        response = ApiResponse.success(
            message="Login successful.",
            data={
                "user": serialize_account(user),
                "access": result["tokens"]["access"],
            },
        )
        return set_refresh_cookie(response, result["tokens"]["refresh"])


class RefreshView(APIView):
    """POST /api/auth/refresh/ - Rotate refresh token and return new access token."""

    permission_classes = [AllowAny]
    service = RefreshService()

    def post(self, request):
        refresh_token = request.COOKIES.get(REFRESH_COOKIE_NAME) or request.data.get(
            REFRESH_COOKIE_NAME
        )

        if not refresh_token:
            return ApiResponse.error(
                message="Refresh token not found.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        tokens = self.service.refresh(refresh_token=refresh_token)

        response = ApiResponse.success(
            message="Access token refreshed successfully.",
            data={"access": tokens["access"]},
        )
        return set_refresh_cookie(response, tokens["refresh"])


class LogoutView(APIView):
    """POST /api/auth/logout/ - Deactivate current session, blacklist token, clear cookie."""

    permission_classes = [AllowAny]
    service = LogoutService()

    def post(self, request):
        refresh_token = request.COOKIES.get(REFRESH_COOKIE_NAME) or request.data.get(
            REFRESH_COOKIE_NAME
        )

        self.service.logout(
            user=request.user if request.user.is_authenticated else None,
            refresh_token=refresh_token,
        )

        response = ApiResponse.success(message="Logout successful.")
        return clear_refresh_cookie(response)


class ChangePasswordView(APIView):
    """POST /api/auth/change-password/ - Change password and invalidate all sessions."""

    permission_classes = [IsAuthenticated]
    service = ChangePasswordService()

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        self.service.change_password(
            user=request.user,
            current_password=serializer.validated_data["current_password"],
            new_password=serializer.validated_data["new_password"],
        )

        response = ApiResponse.success(
            message="Password changed successfully. Please login again with your new password.",
        )
        return clear_refresh_cookie(response)
