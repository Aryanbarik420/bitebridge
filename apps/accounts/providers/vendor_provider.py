from apps.vendors.models import Restaurant
from core.constants.panels import Panel
from .base_provider import BaseAuthProvider


class VendorProvider(BaseAuthProvider):
    model = Restaurant

    def get_panel(self) -> str:
        return Panel.VENDOR
