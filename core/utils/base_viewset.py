from rest_framework import viewsets

from core.exceptions import ValidationException


class BaseViewSet(viewsets.ViewSet):
    """Base ViewSet mirroring lowlevelstr_03 conventions."""

    def get_panel(self, request):
        # 1. Check JWT token first
        if hasattr(request, "auth") and request.auth:
            panel = request.auth.get("panel")
            if panel:
                return panel

        # 2. Check query params
        panel = request.query_params.get("panel")
        if panel:
            return panel

        # 3. Check request body
        if request.method in ("POST", "PUT", "PATCH"):
            panel = request.data.get("panel")
            if panel:
                return panel

        raise ValidationException(errors={"panel": ["Panel is required."]})
