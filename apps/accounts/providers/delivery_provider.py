from apps.delivery.models import DeliveryPartner
from core.constants.panels import Panel
from .base_provider import BaseAuthProvider


class DeliveryProvider(BaseAuthProvider):
    model = DeliveryPartner

    def get_panel(self) -> str:
        return Panel.DELIVERY
