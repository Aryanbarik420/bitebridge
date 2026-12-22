from rest_framework import serializers

from core.constants.panels import Panel


def serialize_account(user) -> dict:
    """Serialize any BaseAccount subclass with panel-specific profile fields."""
    data = {
        "id": user.id,
        "uuid": str(user.uuid),
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "panel": user.panel,
        "is_active": user.is_active,
        "is_verified": user.is_verified,
        "last_login_at": user.last_login_at,
    }

    if user.panel == Panel.VENDOR:
        data.update(
            {
                "restaurant_name": user.restaurant_name,
                "description": user.description,
                "address_line": user.address_line,
                "city": user.city,
                "pincode": user.pincode,
                "latitude": str(user.latitude) if user.latitude is not None else None,
                "longitude": str(user.longitude) if user.longitude is not None else None,
                "is_open": user.is_open,
                "is_approved": user.is_approved,
            }
        )
    elif user.panel == Panel.DELIVERY:
        data.update(
            {
                "vehicle_type": user.vehicle_type,
                "vehicle_registration": user.vehicle_registration,
                "license_number": user.license_number,
                "is_available": user.is_available,
                "is_approved": user.is_approved,
            }
        )
    elif user.panel == Panel.ADMIN:
        data.update(
            {
                "is_staff": user.is_staff,
                "is_superuser": user.is_superuser,
            }
        )

    return data


class ProfileUpdateSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=120, required=False, trim_whitespace=True)
    # Vendor-only editable fields
    restaurant_name = serializers.CharField(
        max_length=150, required=False, trim_whitespace=True
    )
    description = serializers.CharField(required=False, allow_blank=True)
    address_line = serializers.CharField(required=False, trim_whitespace=True)
    city = serializers.CharField(max_length=80, required=False, trim_whitespace=True)
    pincode = serializers.CharField(max_length=10, required=False, trim_whitespace=True)
    latitude = serializers.DecimalField(
        max_digits=9, decimal_places=6, required=False, allow_null=True
    )
    longitude = serializers.DecimalField(
        max_digits=9, decimal_places=6, required=False, allow_null=True
    )
    is_open = serializers.BooleanField(required=False)
    # Delivery-only editable fields
    vehicle_type = serializers.CharField(
        max_length=30, required=False, allow_blank=True
    )
    license_number = serializers.CharField(
        max_length=50, required=False, allow_blank=True
    )
    is_available = serializers.BooleanField(required=False)
