from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.accounts.serializers import ProfileUpdateSerializer, serialize_account
from apps.accounts.services import AccountService
from core.constants.panels import Panel
from core.responses import ApiResponse

ALLOWED_UPDATE_FIELDS = {
    Panel.CUSTOMER: {"full_name"},
    Panel.ADMIN: {"full_name"},
    Panel.VENDOR: {
        "full_name",
        "restaurant_name",
        "description",
        "address_line",
        "city",
        "pincode",
        "latitude",
        "longitude",
        "is_open",
    },
    Panel.DELIVERY: {
        "full_name",
        "vehicle_type",
        "license_number",
        "is_available",
    },
}


class MeView(APIView):
    """
    GET   /api/auth/me/ - Retrieve authenticated user profile.
    PATCH /api/auth/me/ - Update allowed profile fields for the user's panel.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return ApiResponse.success(
            message="Profile fetched successfully.",
            data=serialize_account(request.user),
        )

    def patch(self, request):
        serializer = ProfileUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        user = request.user
        allowed = ALLOWED_UPDATE_FIELDS.get(user.panel, {"full_name"})
        AccountService.update_account(
            user,
            validated_data=serializer.validated_data,
            allowed_fields=allowed,
        )

        return ApiResponse.success(
            message="Profile updated successfully.",
            data=serialize_account(user),
        )
