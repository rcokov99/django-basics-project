from django.contrib.auth.models import Group
from django.test import TestCase

from .constants import DOCTOR_GROUP_NAME, PATIENT_GROUP_NAME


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
