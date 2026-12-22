from django.db import models

from apps.accounts.models.user import BaseAccount
from core.constants.panels import Panel


class DeliveryPartner(BaseAccount):
    """Delivery partner login and profile stored in its own table."""

    vehicle_type = models.CharField(max_length=30, blank=True)
    vehicle_registration = models.CharField(max_length=30, unique=True, null=True, blank=True)
    license_number = models.CharField(max_length=50, blank=True)
    is_available = models.BooleanField(default=False)
    is_approved = models.BooleanField(default=False)

    @property
    def panel(self):
        return Panel.DELIVERY

    class Meta:
        db_table = "delivery_partners"

    def __str__(self):
        return self.full_name
