from django.db import models
from .user import AppUser


class UserAddress(models.Model):
    user = models.ForeignKey(AppUser, on_delete=models.CASCADE, related_name="addresses")
    label = models.CharField(max_length=20, default="HOME")
    address_line = models.TextField()
    city = models.CharField(max_length=80)
    pincode = models.CharField(max_length=10)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    is_default = models.BooleanField(default=False)

    class Meta:
        db_table = "user_addresses"