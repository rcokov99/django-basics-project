from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.template import Context, Template
from django.test import TestCase
from django.urls import reverse

from accounts.constants import PATIENT_GROUP_NAME
from specialists.models import Department, Doctor

User = get_user_model()


class FavoriteAndTagTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.department = Department.objects.create(
            name="Cardiology",
            description="Heart and vascular care.",
        )

        cls.patient_user = User.objects.create_user(
            username="patient_user",
            email="patient@email.com",
            password="testpassword123",
        )
        patients_group = Group.objects.get(name=PATIENT_GROUP_NAME)
        cls.patient_user.groups.add(patients_group)

        cls.doctor_user = User.objects.create_user(
            username="doctor_user",
            email="doctor@email.com",
            password="testpassword123",
        )

        cls.doctor = Doctor.objects.create(
            user=cls.doctor_user,
            full_name="John Doev",
            specialty="Cardiologist",
            bio="Experienced cardiologist.",
            years_of_experience=10,
            department=cls.department,
        )

    def test_favorite_toggle_adds_and_removes(self):
        self.client.force_login(self.patient_user)
        toggle_url = reverse("specialists:doctor-favorite-toggle", args=[self.doctor.pk])

        self.client.post(toggle_url)
        self.assertTrue(self.doctor.favorited_by.filter(pk=self.patient_user.pk).exists())

        self.client.post(toggle_url)
        self.assertFalse(self.doctor.favorited_by.filter(pk=self.patient_user.pk).exists())

    def test_doctor_cannot_favorite_themselves(self):
        self.client.force_login(self.doctor_user)
        toggle_url = reverse("specialists:doctor-favorite-toggle", args=[self.doctor.pk])

        self.client.post(toggle_url)
        self.assertEqual(self.doctor.favorited_by.count(), 0)

    def test_doctor_card_tag_renders_name(self):
        template = Template("{% load doctor_tags %}{% doctor_card doctor %}")
        rendered = template.render(Context({"doctor": self.doctor}))
        self.assertIn(self.doctor.full_name, rendered)

    def test_doctor_create_forbidden_for_patient_uses_403_template(self):
        self.client.force_login(self.patient_user)
        response = self.client.get(reverse("specialists:doctor-create"))
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, "403.html")

    def test_doctor_card_tag_renders_favorite_badge_when_in_favorite_ids(self):
        template = Template("{% load doctor_tags %}{% doctor_card doctor %}")
        rendered = template.render(
            Context({"doctor": self.doctor, "favorite_ids": {self.doctor.pk}})
        )
        self.assertIn("★ Favorite", rendered)

    def test_doctor_card_tag_omits_favorite_badge_without_favorite_ids(self):
        template = Template("{% load doctor_tags %}{% doctor_card doctor %}")
        rendered = template.render(Context({"doctor": self.doctor}))
        self.assertNotIn("★ Favorite", rendered)
