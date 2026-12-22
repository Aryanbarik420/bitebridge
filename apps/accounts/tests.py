from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.test import APIClient, APITestCase
from rest_framework.views import APIView

from apps.accounts.models import AdminUser, AppUser, UserSession
from apps.accounts.permissions import (
    IsAdminPanel,
    IsApprovedDeliveryPartner,
    IsApprovedVendor,
    IsCustomer,
    IsDeliveryPartner,
    IsVendor,
    PanelPermission,
)
from apps.delivery.models import DeliveryPartner
from apps.vendors.models import Restaurant
from core.constants.panels import Panel


@override_settings(
    DEBUG=True,
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "auth-tests-cache",
        }
    },
)
class AuthFlowTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.password = "StrongPass@123"
        self.new_password = "NewStrongPass@456"

        self.customer = AppUser(
            full_name="Alice Customer",
            email="alice@example.com",
            phone="9876543210",
            is_active=True,
        )
        self.customer.set_password(self.password)
        self.customer.save()

        self.admin_user = AdminUser(
            full_name="Root Admin",
            email="admin@example.com",
            phone="9000000001",
            is_active=True,
            is_staff=True,
            is_superuser=True,
        )
        self.admin_user.set_password(self.password)
        self.admin_user.save()

    def _get_captcha(self):
        res = self.client.get(reverse("auth-captcha"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data["success"])
        data = res.data["data"]
        self.assertIn("captcha_id", data)
        self.assertIn("captcha_image", data)
        self.assertIn("captcha_text", data)
        return data["captcha_id"], data["captcha_text"]

    def _login(self, identifier, password, panel, captcha_id=None, captcha=None):
        if captcha_id is None or captcha is None:
            captcha_id, captcha = self._get_captcha()
        return self.client.post(
            reverse("auth-login"),
            {
                "identifier": identifier,
                "password": password,
                "panel": panel,
                "captcha_id": captcha_id,
                "captcha": captcha,
            },
            format="json",
        )

    def test_customer_registration_and_duplicate_checks(self):
        res = self.client.post(
            reverse("customers-list"),
            {
                "full_name": "Bob Customer",
                "email": "Bob@Example.com",
                "phone": "9998887776",
                "password": self.password,
                "confirm_password": self.password,
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(res.data["success"])
        self.assertEqual(res.data["data"]["user"]["email"], "bob@example.com")
        self.assertEqual(res.data["data"]["user"]["panel"], Panel.CUSTOMER)
        self.assertIn("access", res.data["data"])
        self.assertIn("refresh_token", res.cookies)

        # Duplicate email
        dup = self.client.post(
            reverse("customers-list"),
            {
                "full_name": "Bob Two",
                "email": "bob@example.com",
                "phone": "9998887775",
                "password": self.password,
                "confirm_password": self.password,
            },
            format="json",
        )
        self.assertEqual(dup.status_code, status.HTTP_409_CONFLICT)

    def test_vendor_and_delivery_registration_pending_approval(self):
        v_res = self.client.post(
            reverse("vendors-list"),
            {
                "full_name": "Chef Mario",
                "email": "mario@pizza.com",
                "phone": "9111111111",
                "password": self.password,
                "confirm_password": self.password,
                "restaurant_name": "Mario Pizza",
                "address_line": "123 Main St",
                "city": "Bengaluru",
                "pincode": "560001",
            },
            format="json",
        )
        self.assertEqual(v_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(v_res.data["data"]["user"]["panel"], Panel.VENDOR)
        self.assertFalse(v_res.data["data"]["user"]["is_approved"])
        self.assertTrue(Restaurant.objects.filter(email="mario@pizza.com").exists())

        d_res = self.client.post(
            reverse("delivery-partners-list"),
            {
                "full_name": "Sam Rider",
                "email": "sam@rider.com",
                "phone": "9222222222",
                "password": self.password,
                "confirm_password": self.password,
                "vehicle_type": "BIKE",
                "vehicle_registration": "KA01AB1234",
                "license_number": "DL123456",
            },
            format="json",
        )
        self.assertEqual(d_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(d_res.data["data"]["user"]["panel"], Panel.DELIVERY)
        self.assertFalse(d_res.data["data"]["user"]["is_approved"])
        self.assertTrue(
            DeliveryPartner.objects.filter(vehicle_registration="KA01AB1234").exists()
        )

        # Duplicate vehicle registration
        d_dup = self.client.post(
            reverse("delivery-partners-list"),
            {
                "full_name": "Sam Two",
                "email": "sam2@rider.com",
                "phone": "9222222223",
                "password": self.password,
                "confirm_password": self.password,
                "vehicle_registration": "KA01AB1234",
            },
            format="json",
        )
        self.assertEqual(d_dup.status_code, status.HTTP_409_CONFLICT)

    def test_login_with_email_phone_and_captcha_replay_prevention(self):
        captcha_id, captcha_text = self._get_captcha()
        res = self._login(
            "ALICE@EXAMPLE.COM", self.password, Panel.CUSTOMER, captcha_id, captcha_text.lower()
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access", res.data["data"])
        self.assertIn("refresh_token", res.cookies)

        # Replaying same captcha fails
        replay = self._login(
            "alice@example.com", self.password, Panel.CUSTOMER, captcha_id, captcha_text
        )
        self.assertEqual(replay.status_code, status.HTTP_400_BAD_REQUEST)

        # Login with phone works
        phone_res = self._login("9876543210", self.password, Panel.CUSTOMER)
        self.assertEqual(phone_res.status_code, status.HTTP_200_OK)

        # Admin panel login works
        admin_res = self._login("admin@example.com", self.password, Panel.ADMIN)
        self.assertEqual(admin_res.status_code, status.HTTP_200_OK)
        self.assertEqual(admin_res.data["data"]["user"]["panel"], Panel.ADMIN)

    def test_inactive_user_and_wrong_password(self):
        self.customer.is_active = False
        self.customer.save(update_fields=["is_active"])

        wrong = self._login("alice@example.com", "WrongPass!", Panel.CUSTOMER)
        self.assertEqual(wrong.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertIn("Invalid", wrong.data["message"])

        inactive = self._login("alice@example.com", self.password, Panel.CUSTOMER)
        self.assertEqual(inactive.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertIn("inactive", inactive.data["message"].lower())

    def test_me_get_patch_and_refresh_rotation_and_logout(self):
        login_res = self._login("alice@example.com", self.password, Panel.CUSTOMER)
        access = login_res.data["data"]["access"]
        old_refresh = login_res.cookies["refresh_token"].value

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        me_res = self.client.get(reverse("auth-me"))
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)
        self.assertEqual(me_res.data["data"]["full_name"], "Alice Customer")

        patch_res = self.client.patch(
            reverse("auth-me"), {"full_name": "Alice Updated"}, format="json"
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["data"]["full_name"], "Alice Updated")

        # Refresh token rotation
        self.client.credentials()
        self.client.cookies["refresh_token"] = old_refresh
        ref_res = self.client.post(reverse("auth-refresh"))
        self.assertEqual(ref_res.status_code, status.HTTP_200_OK)
        new_access = ref_res.data["data"]["access"]
        new_refresh = ref_res.cookies["refresh_token"].value
        self.assertNotEqual(old_refresh, new_refresh)

        # Reusing old refresh token fails
        self.client.cookies["refresh_token"] = old_refresh
        old_ref_res = self.client.post(reverse("auth-refresh"))
        self.assertEqual(old_ref_res.status_code, status.HTTP_401_UNAUTHORIZED)

        # Old access token is invalidated after rotation
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        self.assertEqual(
            self.client.get(reverse("auth-me")).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # New access token works
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {new_access}")
        self.assertEqual(
            self.client.get(reverse("auth-me")).status_code, status.HTTP_200_OK
        )

        # Logout deactivates session and clears login flag
        self.client.cookies["refresh_token"] = new_refresh
        logout_res = self.client.post(reverse("auth-logout"))
        self.assertEqual(logout_res.status_code, status.HTTP_200_OK)
        self.customer.refresh_from_db()
        self.assertFalse(self.customer.is_login)

        # Access token rejected after logout
        self.assertEqual(
            self.client.get(reverse("auth-me")).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_multi_device_and_change_password_invalidates_all(self):
        client_a = APIClient()
        client_b = APIClient()

        cid, ctxt = self._get_captcha()
        res_a = client_a.post(
            reverse("auth-login"),
            {
                "identifier": "alice@example.com",
                "password": self.password,
                "panel": Panel.CUSTOMER,
                "captcha_id": cid,
                "captcha": ctxt,
            },
            format="json",
        )
        cid2, ctxt2 = self._get_captcha()
        res_b = client_b.post(
            reverse("auth-login"),
            {
                "identifier": "alice@example.com",
                "password": self.password,
                "panel": Panel.CUSTOMER,
                "captcha_id": cid2,
                "captcha": ctxt2,
            },
            format="json",
        )

        access_a = res_a.data["data"]["access"]
        access_b = res_b.data["data"]["access"]
        client_a.credentials(HTTP_AUTHORIZATION=f"Bearer {access_a}")
        client_b.credentials(HTTP_AUTHORIZATION=f"Bearer {access_b}")

        self.assertEqual(client_a.get(reverse("auth-me")).status_code, status.HTTP_200_OK)
        self.assertEqual(client_b.get(reverse("auth-me")).status_code, status.HTTP_200_OK)
        self.assertEqual(
            UserSession.objects.filter(
                user_id=self.customer.id, panel=Panel.CUSTOMER, is_active=True
            ).count(),
            2,
        )

        # Logout device A only -> device B remains active
        client_a.post(reverse("auth-logout"))
        self.assertEqual(client_a.get(reverse("auth-me")).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(client_b.get(reverse("auth-me")).status_code, status.HTTP_200_OK)
        self.customer.refresh_from_db()
        self.assertTrue(self.customer.is_login)

        # Change password from device B -> invalidates device B too
        cp_res = client_b.post(
            reverse("auth-change-password"),
            {
                "current_password": self.password,
                "new_password": self.new_password,
                "confirm_password": self.new_password,
            },
            format="json",
        )
        self.assertEqual(cp_res.status_code, status.HTTP_200_OK)
        self.assertEqual(client_b.get(reverse("auth-me")).status_code, status.HTTP_401_UNAUTHORIZED)
        self.customer.refresh_from_db()
        self.assertFalse(self.customer.is_login)
        self.assertTrue(self.customer.check_password(self.new_password))

        # Login with new password works
        new_login = self._login("alice@example.com", self.new_password, Panel.CUSTOMER)
        self.assertEqual(new_login.status_code, status.HTTP_200_OK)

    def test_permissions(self):
        class DummyView(APIView):
            PANEL = Panel.VENDOR
            permission_classes = [IsAuthenticated, PanelPermission]

        req = type("Req", (), {"user": self.customer})()
        self.assertTrue(IsCustomer().has_permission(req, DummyView()))
        self.assertFalse(IsVendor().has_permission(req, DummyView()))
        self.assertFalse(IsDeliveryPartner().has_permission(req, DummyView()))
        self.assertFalse(IsAdminPanel().has_permission(req, DummyView()))
        self.assertFalse(PanelPermission().has_permission(req, DummyView()))

        vendor = Restaurant(
            full_name="V",
            email="v@x.com",
            phone="9333333333",
            restaurant_name="R",
            address_line="A",
            city="C",
            pincode="123456",
            is_approved=False,
        )
        v_req = type("Req", (), {"user": vendor})()
        self.assertTrue(IsVendor().has_permission(v_req, DummyView()))
        self.assertFalse(IsApprovedVendor().has_permission(v_req, DummyView()))
        vendor.is_approved = True
        self.assertTrue(IsApprovedVendor().has_permission(v_req, DummyView()))

        rider = DeliveryPartner(
            full_name="D", email="d@x.com", phone="9444444444", is_approved=False
        )
        d_req = type("Req", (), {"user": rider})()
        self.assertTrue(IsDeliveryPartner().has_permission(d_req, DummyView()))
        self.assertFalse(IsApprovedDeliveryPartner().has_permission(d_req, DummyView()))
        rider.is_approved = True
        self.assertTrue(IsApprovedDeliveryPartner().has_permission(d_req, DummyView()))

    def test_viewset_crud_toggle_active_and_approve(self):
        # Register a second customer & a vendor
        c2_res = self.client.post(
            reverse("customers-list"),
            {
                "full_name": "Charlie Customer",
                "email": "charlie@example.com",
                "phone": "9888888888",
                "password": self.password,
                "confirm_password": self.password,
            },
            format="json",
        )
        c2_id = c2_res.data["data"]["user"]["id"]
        c2_access = c2_res.data["data"]["access"]

        v_res = self.client.post(
            reverse("vendors-list"),
            {
                "full_name": "Chef Luigi",
                "email": "luigi@pasta.com",
                "phone": "9777777777",
                "password": self.password,
                "confirm_password": self.password,
                "restaurant_name": "Luigi Pasta",
                "address_line": "456 Food Ln",
                "city": "Bengaluru",
                "pincode": "560002",
            },
            format="json",
        )
        v_id = v_res.data["data"]["user"]["id"]

        # Customer cannot list all customers or retrieve another customer
        c_login = self._login("alice@example.com", self.password, Panel.CUSTOMER)
        alice_access = c_login.data["data"]["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {alice_access}")
        self.assertEqual(
            self.client.get(reverse("customers-list")).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.get(reverse("customers-detail", args=[c2_id])).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        # Owner CAN retrieve and update self
        self.assertEqual(
            self.client.get(
                reverse("customers-detail", args=[self.customer.id])
            ).status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            self.client.patch(
                reverse("customers-detail", args=[self.customer.id]),
                {"full_name": "Alice Via ViewSet"},
                format="json",
            ).status_code,
            status.HTTP_200_OK,
        )

        # Admin CAN list, filter, toggle-active, approve, and soft-delete
        admin_login = self._login("admin@example.com", self.password, Panel.ADMIN)
        admin_access = admin_login.data["data"]["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {admin_access}")

        list_res = self.client.get(reverse("customers-list"))
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data["data"]), 2)

        # Filter vendors by is_approved=false
        v_list = self.client.get(reverse("vendors-list") + "?is_approved=false")
        self.assertEqual(v_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(v_list.data["data"]), 1)

        # Approve vendor
        app_res = self.client.patch(
            reverse("vendors-approve", args=[v_id]),
            {"is_approved": True},
            format="json",
        )
        self.assertEqual(app_res.status_code, status.HTTP_200_OK)
        self.assertTrue(app_res.data["data"]["is_approved"])

        # Deactivate Charlie -> invalidates Charlie's active token
        deact = self.client.patch(
            reverse("customers-toggle-active", args=[c2_id]),
            {"is_active": False},
            format="json",
        )
        self.assertEqual(deact.status_code, status.HTTP_200_OK)
        self.assertFalse(deact.data["data"]["is_active"])

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {c2_access}")
        self.assertEqual(
            self.client.get(reverse("auth-me")).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # Soft-delete Charlie as admin
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {admin_access}")
        del_res = self.client.delete(reverse("customers-detail", args=[c2_id]))
        self.assertEqual(del_res.status_code, status.HTTP_200_OK)
        self.assertTrue(AppUser.objects.get(pk=c2_id).is_delete)
        self.assertEqual(
            self.client.get(reverse("customers-detail", args=[c2_id])).status_code,
            status.HTTP_404_NOT_FOUND,
        )
