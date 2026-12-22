from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from core.constants.panels import Panel


def _validate_strong_password(value: str) -> str:
    try:
        validate_password(value)
    except DjangoValidationError as exc:
        raise serializers.ValidationError(list(exc.messages))
    return value


class LoginSerializer(serializers.Serializer):
    identifier = serializers.CharField(
        max_length=254,
        required=True,
        trim_whitespace=True,
        error_messages={
            "required": "Email or phone number is required.",
            "blank": "Email or phone number is required.",
        },
    )
    password = serializers.CharField(
        required=True,
        write_only=True,
        trim_whitespace=False,
        error_messages={
            "required": "Password is required.",
            "blank": "Password is required.",
        },
    )
    captcha_id = serializers.UUIDField(
        required=True,
        error_messages={
            "required": "Captcha session is required.",
            "null": "Captcha session is required.",
            "invalid": "Invalid captcha session.",
        },
    )
    captcha = serializers.CharField(
        required=True,
        error_messages={
            "required": "Captcha is required.",
            "blank": "Captcha is required.",
        },
    )
    panel = serializers.ChoiceField(
        choices=Panel.CHOICES,
        required=True,
        error_messages={
            "required": "Panel is required.",
            "invalid_choice": "Invalid panel selected.",
        },
    )


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(
        required=True,
        write_only=True,
        trim_whitespace=False,
    )
    new_password = serializers.CharField(
        required=True,
        write_only=True,
        trim_whitespace=False,
    )
    confirm_password = serializers.CharField(
        required=True,
        write_only=True,
        trim_whitespace=False,
    )

    def validate_new_password(self, value):
        return _validate_strong_password(value)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": ["New password and confirm password do not match."]}
            )
        return attrs


class BaseRegisterSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=120, trim_whitespace=True)
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=15, trim_whitespace=True)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    confirm_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_phone(self, value):
        cleaned = value.strip()
        digits = cleaned.lstrip("+")
        if not digits.isdigit() or not (7 <= len(digits) <= 15):
            raise serializers.ValidationError("Enter a valid phone number.")
        return cleaned

    def validate_password(self, value):
        return _validate_strong_password(value)

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": ["Password and confirm password do not match."]}
            )
        return attrs


class CustomerRegisterSerializer(BaseRegisterSerializer):
    pass


class VendorRegisterSerializer(BaseRegisterSerializer):
    restaurant_name = serializers.CharField(max_length=150, trim_whitespace=True)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    address_line = serializers.CharField(trim_whitespace=True)
    city = serializers.CharField(max_length=80, trim_whitespace=True)
    pincode = serializers.CharField(max_length=10, trim_whitespace=True)
    latitude = serializers.DecimalField(
        max_digits=9, decimal_places=6, required=False, allow_null=True, default=None
    )
    longitude = serializers.DecimalField(
        max_digits=9, decimal_places=6, required=False, allow_null=True, default=None
    )


class DeliveryRegisterSerializer(BaseRegisterSerializer):
    vehicle_type = serializers.CharField(
        max_length=30, required=False, allow_blank=True, default=""
    )
    vehicle_registration = serializers.CharField(
        max_length=30, required=False, allow_blank=True, allow_null=True, default=None
    )
    license_number = serializers.CharField(
        max_length=50, required=False, allow_blank=True, default=""
    )

    def validate_vehicle_registration(self, value):
        if value is not None and value.strip() == "":
            return None
        return value.strip() if value is not None else None
