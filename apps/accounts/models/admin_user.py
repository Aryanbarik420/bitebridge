from django.db import models

from core.constants.panels import Panel
from .user import BaseAccount


class AdminUser(BaseAccount):
    """Administrator account stored separately from customer accounts."""

    is_staff = models.BooleanField(default=True)
    is_superuser = models.BooleanField(default=False)

    @property
    def panel(self):
        return Panel.ADMIN

    class Meta:
        db_table = "admin_users"

    def __str__(self):
        return self.full_name
