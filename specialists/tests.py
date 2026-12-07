from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.template import Context, Template
from django.test import TestCase
from django.urls import reverse

from accounts.constants import DOCTOR_GROUP_NAME, PATIENT_GROUP_NAME
from reviews.models import Review
from specialists.models import Department, Doctor, Service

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
            email="patient@example.com",
            password="testpassword123",
        )
        patients_group = Group.objects.get(name=PATIENT_GROUP_NAME)
        cls.patient_user.groups.add(patients_group)

        cls.doctor_user = User.objects.create_user(
            username="doctor_user",
            email="doctor@example.com",
            password="testpassword123",
        )

        cls.doctor = Doctor.objects.create(
            user=cls.doctor_user,
            full_name="Andrei Petrov",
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


class DoctorOwnershipAndSearchTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.department = Department.objects.create(
            name="Cardiology",
            description="Heart and vascular care.",
        )
        cls.service = Service.objects.create(
            name="Consultation",
            description="Standard heart consultation.",
            price="100.00",
            duration_minutes=30,
        )

        cls.patient_user = User.objects.create_user(
            username="patient_one",
            email="patient_one@example.com",
            password="testpassword123",
        )
        cls.second_patient_user = User.objects.create_user(
            username="patient_two",
            email="patient_two@example.com",
            password="testpassword123",
        )
        patients_group = Group.objects.get(name=PATIENT_GROUP_NAME)
        cls.patient_user.groups.add(patients_group)
        cls.second_patient_user.groups.add(patients_group)

        cls.doctor_user = User.objects.create_user(
            username="doctor_koleva",
            email="koleva@example.com",
            password="testpassword123",
        )
        cls.doctor_koleva = Doctor.objects.create(
            user=cls.doctor_user,
            full_name="Elena Koleva",
            specialty="Cardiologist",
            bio="Experienced cardiologist.",
            years_of_experience=10,
            department=cls.department,
        )
        cls.doctor_koleva.services.add(cls.service)

        cls.other_doctor_user = User.objects.create_user(
            username="doctor_petrov",
            email="petrov@example.com",
            password="testpassword123",
        )
        cls.doctor_petrov = Doctor.objects.create(
            user=cls.other_doctor_user,
            full_name="Andrei Petrov",
            specialty="Cardiologist",
            bio="Fellow cardiologist.",
            years_of_experience=6,
            department=cls.department,
        )
        cls.doctor_petrov.services.add(cls.service)

    def test_other_doctor_cannot_edit_or_delete_doctor(self):
        self.client.force_login(self.other_doctor_user)
        edit_url = reverse("specialists:doctor-edit", args=[self.doctor_koleva.pk])
        delete_url = reverse("specialists:doctor-delete", args=[self.doctor_koleva.pk])

        self.assertEqual(self.client.get(edit_url).status_code, 403)
        self.assertEqual(self.client.get(delete_url).status_code, 403)

    def test_owner_can_access_doctor_edit(self):
        self.client.force_login(self.doctor_user)
        edit_url = reverse("specialists:doctor-edit", args=[self.doctor_koleva.pk])

        response = self.client.get(edit_url)
        self.assertEqual(response.status_code, 200)

    def test_doctor_list_search_filters_by_query(self):
        response = self.client.get(reverse("specialists:doctor-list"), {"q": "Koleva"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Koleva")
        self.assertNotContains(response, "Petrov")

    def test_average_rating_with_reviews_and_without_reviews(self):
        Review.objects.create(
            doctor=self.doctor_koleva,
            author=self.patient_user,
            rating=4,
            comment="Very thorough.",
        )
        Review.objects.create(
            doctor=self.doctor_koleva,
            author=self.second_patient_user,
            rating=5,
            comment="Great experience.",
        )

        self.assertAlmostEqual(self.doctor_koleva.average_rating, 4.5)
        self.assertAlmostEqual(self.doctor_petrov.average_rating, 0.0)

    def test_existing_doctor_profile_redirects_from_create_to_edit(self):
        self.client.force_login(self.doctor_user)
        response = self.client.get(reverse("specialists:doctor-create"))
        self.assertRedirects(
            response,
            reverse("specialists:doctor-edit", args=[self.doctor_koleva.pk]),
        )


class DoctorCreateInitialTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.department = Department.objects.create(
            name="Cardiology",
            description="Heart and vascular care.",
        )
        cls.profileless_doctor_user = User.objects.create_user(
            username="new_doctor_profile",
            email="new_doctor_profile@example.com",
            password="testpassword123",
            first_name="Elena",
            last_name="Vance",
        )
        doctors_group = Group.objects.get(name=DOCTOR_GROUP_NAME)
        cls.profileless_doctor_user.groups.add(doctors_group)

    def test_doctor_create_prefills_full_name_and_department_from_query(self):
        self.client.force_login(self.profileless_doctor_user)
        response = self.client.get(
            reverse("specialists:doctor-create"),
            {"department": self.department.pk},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["form"].initial["full_name"],
            self.profileless_doctor_user.get_full_name(),
        )
        self.assertEqual(
            response.context["form"].initial["department"],
            str(self.department.pk),
        )
