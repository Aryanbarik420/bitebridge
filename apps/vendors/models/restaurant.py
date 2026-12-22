from django.db import models

from apps.accounts.models.user import BaseAccount
from core.constants.panels import Panel


class Restaurant(BaseAccount):
    """Vendor login and restaurant profile stored in its own table."""

    restaurant_name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    address_line = models.TextField()
    city = models.CharField(max_length=80)
    pincode = models.CharField(max_length=10)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    is_open = models.BooleanField(default=False)
    is_approved = models.BooleanField(default=False)

    @property
    def panel(self):
        return Panel.VENDOR

    class Meta:
        db_table = "restaurants"

    def __str__(self):
        return self.restaurant_name
