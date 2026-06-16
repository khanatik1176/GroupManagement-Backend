from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from accounts.password_reset import (
    build_password_reset_link,
    encode_user_uid,
    validate_password_reset_token,
)

User = get_user_model()


class PasswordResetTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="resetme",
            email="resetme@example.com",
            password="oldpass123",
        )

    def test_request_sends_email_for_known_user(self):
        with self.settings(
            EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
            FRONTEND_URL="http://localhost:3000",
        ):
            response = self.client.post(
                reverse("password-reset"),
                {"email": "resetme@example.com"},
                content_type="application/json",
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/reset-password?", mail.outbox[0].body)

    def test_request_does_not_reveal_missing_email(self):
        with self.settings(
            EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        ):
            response = self.client.post(
                reverse("password-reset"),
                {"email": "missing@example.com"},
                content_type="application/json",
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

    def test_validate_and_confirm_reset_password(self):
        uid = encode_user_uid(self.user)
        link = build_password_reset_link(self.user)
        token = link.split("token=")[1]

        validate_response = self.client.get(
            reverse("password-reset-validate"),
            {"uid": uid, "token": token},
        )
        self.assertEqual(validate_response.status_code, 200)
        self.assertTrue(validate_response.json()["valid"])

        confirm_response = self.client.post(
            reverse("password-reset-confirm"),
            {
                "uid": uid,
                "token": token,
                "password": "newpass123",
                "password_confirm": "newpass123",
            },
            content_type="application/json",
        )
        self.assertEqual(confirm_response.status_code, 200)

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("newpass123"))
        self.assertIsNone(validate_password_reset_token(uid, token))
