from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

LOGIN_URL = "/api/user/login/"
ME_URL = "/api/user/me/"


class EmailUserTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            "bob@Cinema.COM", "secret1"
        )

    def test_user_has_no_username(self) -> None:
        self.assertEqual(get_user_model().USERNAME_FIELD, "email")
        field_names = [
            field.name for field in get_user_model()._meta.get_fields()
        ]
        self.assertNotIn("username", field_names)
        self.assertEqual(self.user.email, "bob@cinema.com")

    def test_email_is_required_and_unique(self) -> None:
        with self.assertRaises(ValueError):
            get_user_model().objects.create_user("", "secret1")

        response = self.client.post(
            "/api/user/register/",
            {"email": "bob@cinema.com", "password": "secret2"},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_superuser_gets_admin_rights(self) -> None:
        admin = get_user_model().objects.create_superuser(
            "admin@cinema.com", "secret1"
        )

        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)

    def test_token_from_email_login_gives_access(self) -> None:
        token = self.client.post(
            LOGIN_URL, {"email": "bob@cinema.com", "password": "secret1"}
        ).data["token"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        response = self.client.get(ME_URL)

        self.assertEqual(response.data["email"], "bob@cinema.com")

    def test_login_with_username_or_wrong_password_fails(self) -> None:
        payloads = (
            {"username": "bob@cinema.com", "password": "secret1"},
            {"email": "bob@cinema.com", "password": "wrong"},
            {"email": "nobody@cinema.com", "password": "secret1"},
        )
        for payload in payloads:
            with self.subTest(payload):
                response = self.client.post(LOGIN_URL, payload)
                self.assertEqual(
                    response.status_code, status.HTTP_400_BAD_REQUEST
                )
                self.assertNotIn("token", response.data)
