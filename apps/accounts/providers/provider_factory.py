from core.constants.panels import Panel
from core.exceptions import ValidationException
from .admin_provider import AdminProvider
from .customer_provider import CustomerProvider
from .delivery_provider import DeliveryProvider
from .vendor_provider import VendorProvider


class ProviderFactory:
    _providers = {
        Panel.CUSTOMER: CustomerProvider(),
        Panel.VENDOR: VendorProvider(),
        Panel.DELIVERY: DeliveryProvider(),
        Panel.ADMIN: AdminProvider(),
    }

    @classmethod
    def get_provider(cls, panel: str):
        provider = cls._providers.get(panel)
        if provider is None:
            raise ValidationException(message=f"Invalid panel: {panel}")
        return provider
