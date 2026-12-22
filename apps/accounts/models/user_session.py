from django.db import models


class UserSession(models.Model):
    """Tracks active JWT sessions across all panels (customer, vendor, delivery, admin)."""

    id = models.BigAutoField(primary_key=True)
    user_id = models.BigIntegerField()
    panel = models.CharField(max_length=30)
    access_jti = models.CharField(max_length=255, unique=True)
    refresh_jti = models.CharField(max_length=255, unique=True)
    refresh_token = models.TextField(blank=True, null=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    last_activity = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "user_sessions"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user_id", "panel", "is_active"]),
        ]

    def __str__(self):
        return f"{self.panel}:{self.user_id} ({'active' if self.is_active else 'inactive'})"
