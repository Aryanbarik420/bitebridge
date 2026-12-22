from apps.accounts.models import AdminUser
from core.constants.panels import Panel
from .base_provider import BaseAuthProvider


class AdminProvider(BaseAuthProvider):
    model = AdminUser

    def get_panel(self) -> str:
        return Panel.ADMIN
