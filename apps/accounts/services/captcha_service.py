import base64
import io
import uuid

from captcha.image import ImageCaptcha
from django.conf import settings
from django.core.cache import cache

from core.exceptions import ValidationException


class CaptchaService:
    """Generates and validates single-use image CAPTCHAs backed by Django cache."""

    TTL_SECONDS = 300

    @staticmethod
    def _cache_key(captcha_id: str) -> str:
        return f"captcha:{captcha_id}"

    def generate(self) -> dict:
        captcha_text = uuid.uuid4().hex[:5].upper()
        captcha_id = str(uuid.uuid4())

        cache.set(
            self._cache_key(captcha_id),
            captcha_text,
            timeout=self.TTL_SECONDS,
        )

        image = ImageCaptcha(width=180, height=60)
        buffer = io.BytesIO()
        image.write(captcha_text, buffer)
        image_base64 = base64.b64encode(buffer.getvalue()).decode()

        response = {
            "captcha_id": captcha_id,
            "captcha_image": f"data:image/png;base64,{image_base64}",
        }

        if settings.DEBUG:
            response["captcha_text"] = captcha_text

        return response

    def validate(self, *, captcha_id, captcha: str) -> None:
        key = self._cache_key(str(captcha_id))
        actual = cache.get(key)

        if not actual:
            raise ValidationException(message="Captcha expired.")

        if actual.upper() != (captcha or "").strip().upper():
            raise ValidationException(message="Invalid captcha.")

        # Prevent replay attacks
        cache.delete(key)
