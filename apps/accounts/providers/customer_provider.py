from apps.accounts.models import AppUser
from core.constants.panels import Panel
from .base_provider import BaseAuthProvider


class CustomerProvider(BaseAuthProvider):
    model = AppUser

    def get_panel(self) -> str:
        return Panel.CUSTOMER
