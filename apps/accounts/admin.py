from django.contrib import admin

from apps.accounts.models import AdminUser, AppUser, UserAddress, UserSession


@admin.register(AppUser)
class AppUserAdmin(admin.ModelAdmin):
    list_display = ("id", "full_name", "email", "phone", "is_active", "is_verified", "is_login")
    search_fields = ("full_name", "email", "phone")
    list_filter = ("is_active", "is_verified", "is_delete")


@admin.register(AdminUser)
class AdminUserAdmin(admin.ModelAdmin):
    list_display = ("id", "full_name", "email", "phone", "is_active", "is_staff", "is_superuser")
    search_fields = ("full_name", "email", "phone")
    list_filter = ("is_active", "is_staff", "is_superuser", "is_delete")


@admin.register(UserAddress)
class UserAddressAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "label", "city", "pincode", "is_default")
    search_fields = ("user__email", "city", "pincode")


@admin.register(UserSession)
class UserSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "user_id", "panel", "ip_address", "is_active", "last_activity", "created_at")
    search_fields = ("user_id", "panel", "access_jti", "refresh_jti")
    list_filter = ("panel", "is_active")
