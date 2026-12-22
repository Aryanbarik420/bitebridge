import uuid

from django.contrib.auth.hashers import check_password as verify_password
from django.contrib.auth.hashers import make_password
from django.db import models

from core.constants.panels import Panel


class BaseAccount(models.Model):
    """Shared account fields copied into each concrete role table."""

    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    full_name = models.CharField(max_length=120)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15, unique=True)
    password_hash = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    is_delete = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    is_login = models.BooleanField(default=False)
    last_login_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def set_password(self, raw_password):
        self.password_hash = make_password(raw_password)

    def check_password(self, raw_password):
        return verify_password(raw_password, self.password_hash)


class AppUser(BaseAccount):
    """Customer account; vendor, delivery, and admin accounts have own tables."""

    @property
    def panel(self):
        return Panel.CUSTOMER

    class Meta:
        db_table = "app_users"

    def __str__(self):
        return self.full_name
