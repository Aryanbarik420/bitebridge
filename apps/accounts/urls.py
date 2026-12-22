from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.accounts.views import (
    CaptchaView,
    ChangePasswordView,
    CustomerViewSet,
    DeliveryPartnerViewSet,
    LoginView,
    LogoutView,
    MeView,
    RefreshView,
    VendorViewSet,
)

router = DefaultRouter()
router.register("customers", CustomerViewSet, basename="customers")
router.register("vendors", VendorViewSet, basename="vendors")
router.register("delivery-partners", DeliveryPartnerViewSet, basename="delivery-partners")

urlpatterns = [
    # Auth action APIViews (non-CRUD)
    path("captcha/", CaptchaView.as_view(), name="auth-captcha"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("me/", MeView.as_view(), name="auth-me"),
    path("change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
    # Account CRUD ViewSets
    path("", include(router.urls)),
]
