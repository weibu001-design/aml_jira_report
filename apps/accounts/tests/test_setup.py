from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class InitialSetupTests(TestCase):
    def test_first_visit_creates_admin_and_logs_in(self):
        response = self.client.post(reverse("accounts:setup"), {
            "username": "admin",
            "email": "admin@example.com",
            "password1": "Safe-password-2026",
            "password2": "Safe-password-2026",
        })

        user = get_user_model().objects.get(username="admin")
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.is_staff)
        self.assertEqual(response.status_code, 302)

    def test_setup_is_closed_after_first_user(self):
        get_user_model().objects.create_user("existing")
        response = self.client.get(reverse("accounts:setup"))
        self.assertEqual(response.status_code, 404)
