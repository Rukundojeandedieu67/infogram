from django.test import TestCase, override_settings
from django.urls import reverse

from .models import User


class EmailAccountTests(TestCase):
    def test_email_is_the_login_identifier(self):
        user = User.objects.create_user(
            email="member@example.com",
            password="A-long-test-password-2026",
        )
        self.assertEqual(User.USERNAME_FIELD, "email")
        self.assertEqual(user.email, "member@example.com")

    def test_signup_page_is_available(self):
        response = self.client.get(reverse("account_signup"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Create your account")

    def test_shared_layout_uses_brand_logo_and_favicon(self):
        response = self.client.get(reverse("account_signup"))
        self.assertContains(response, "images/infohub-logo.png")
        self.assertContains(response, "images/favicon.ico")
        self.assertContains(response, "images/favicon.png")

    @override_settings(
        SOCIALACCOUNT_PROVIDERS={
            "google": {
                "APP": {
                    "client_id": "test-client-id",
                    "secret": "test-client-secret",
                    "key": "",
                }
            }
        }
    )
    def test_google_sign_up_button_appears_when_provider_is_configured(self):
        response = self.client.get(reverse("account_signup"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sign up with Google")
        self.assertContains(response, "/accounts/google/login/")

    def test_staff_user_can_open_custom_user_admin_add_form(self):
        admin_user = User.objects.create_superuser(
            email="owner@example.com",
            password="A-long-test-password-2026",
        )
        self.client.force_login(admin_user)
        response = self.client.get(reverse("admin:accounts_user_add"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Email")
        self.assertNotContains(response, "Username")
