from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from .constants import DOCTOR_GROUP_NAME, PATIENT_GROUP_NAME

User = get_user_model()


class RoleGroupPermissionsTests(TestCase):
    def test_patients_group_has_expected_permissions(self):
        group = Group.objects.get(name=PATIENT_GROUP_NAME)
        codenames = set(group.permissions.values_list("codename", flat=True))
        expected = {
            "view_appointment",
            "add_appointment",
            "change_appointment",
            "delete_appointment",
            "view_review",
            "add_review",
            "change_review",
            "delete_review",
            "view_doctor",
            "view_service",
            "view_department",
        }
        self.assertEqual(codenames, expected)

    def test_doctors_group_has_expected_permissions(self):
        group = Group.objects.get(name=DOCTOR_GROUP_NAME)
        codenames = set(group.permissions.values_list("codename", flat=True))
        expected = {
            "view_doctor",
            "add_doctor",
            "change_doctor",
            "delete_doctor",
            "view_service",
            "view_department",
            "view_appointment",
            "view_review",
        }
        self.assertEqual(codenames, expected)


class ProfileTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="patient1",
            email="patient1@example.com",
            password="testpassword123",
            first_name="Andrei",
            last_name="Ivanov",
        )

    def test_profile_redirects_anonymous_users(self):
        profile_url = reverse("accounts:profile")
        response = self.client.get(profile_url)
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={profile_url}")

    def test_profile_edit_saves_phone_number(self):
        self.client.force_login(self.user)
        edit_url = reverse("accounts:profile-edit")
        response = self.client.post(
            edit_url,
            data={
                "first_name": "Andrei",
                "last_name": "Ivanov",
                "email": "patient1@example.com",
                "phone_number": "+359888123456",
            },
        )
        self.assertRedirects(response, reverse("accounts:profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.phone_number, "+359888123456")


class RegistrationTests(TestCase):
    def _register_payload(self, username, email, role):
        return {
            "username": username,
            "email": email,
            "first_name": "Elena",
            "last_name": "Koleva",
            "password1": "StrongPass!234",
            "password2": "StrongPass!234",
            "role": role,
        }

    def test_registration_assigns_patient_group(self):
        response = self.client.post(
            reverse("accounts:register"),
            data=self._register_payload(
                username="new_patient",
                email="new_patient@example.com",
                role=PATIENT_GROUP_NAME,
            ),
        )
        self.assertRedirects(response, reverse("accounts:login"))

        user = User.objects.filter(username="new_patient").first()
        self.assertIsNotNone(user)
        self.assertTrue(user.groups.filter(name=PATIENT_GROUP_NAME).exists())
        self.assertFalse(user.groups.filter(name=DOCTOR_GROUP_NAME).exists())

    def test_registration_assigns_doctor_group(self):
        response = self.client.post(
            reverse("accounts:register"),
            data=self._register_payload(
                username="new_doctor",
                email="new_doctor@example.com",
                role=DOCTOR_GROUP_NAME,
            ),
        )
        self.assertRedirects(response, reverse("accounts:login"))

        user = User.objects.filter(username="new_doctor").first()
        self.assertIsNotNone(user)
        self.assertTrue(user.groups.filter(name=DOCTOR_GROUP_NAME).exists())
        self.assertFalse(user.groups.filter(name=PATIENT_GROUP_NAME).exists())
