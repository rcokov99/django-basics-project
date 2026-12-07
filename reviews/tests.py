from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from accounts.constants import PATIENT_GROUP_NAME
from reviews.exceptions import ReviewAlreadyExistsError
from reviews.models import Review
from specialists.models import Department, Doctor

User = get_user_model()


class ReviewAlreadyExistsErrorTests(SimpleTestCase):
    def test_default_message(self):
        error = ReviewAlreadyExistsError()
        self.assertEqual(str(error), ReviewAlreadyExistsError.default_message)

    def test_custom_message(self):
        custom_message = "You already reviewed Dr. Petrov."
        error = ReviewAlreadyExistsError(custom_message)
        self.assertEqual(str(error), custom_message)


class ReviewCreationGuardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.department = Department.objects.create(
            name="Cardiology",
            description="Heart and vascular care.",
        )

        cls.patient_user = User.objects.create_user(
            username="review_patient",
            email="review_patient@example.com",
            password="testpassword123",
        )
        patients_group = Group.objects.get(name=PATIENT_GROUP_NAME)
        cls.patient_user.groups.add(patients_group)

        cls.doctor_user = User.objects.create_user(
            username="review_doctor",
            email="review_doctor@example.com",
            password="testpassword123",
        )
        add_review_perm = Permission.objects.get(codename="add_review", content_type__app_label="reviews")
        cls.doctor_user.user_permissions.add(add_review_perm)

        cls.doctor = Doctor.objects.create(
            user=cls.doctor_user,
            full_name="Elena Koleva",
            specialty="Cardiologist",
            bio="Experienced cardiologist.",
            years_of_experience=10,
            department=cls.department,
        )

    def test_duplicate_review_blocked(self):
        self.client.force_login(self.patient_user)
        url = reverse("reviews:review-create", args=[self.doctor.pk])
        payload = {
            "rating": 5,
            "comment": "Very thorough and attentive during my visit.",
        }

        self.client.post(url, data=payload)
        self.assertEqual(Review.objects.count(), 1)

        self.client.post(url, data=payload)
        self.assertEqual(Review.objects.count(), 1)

    def test_own_listing_cannot_be_reviewed(self):
        self.client.force_login(self.doctor_user)
        url = reverse("reviews:review-create", args=[self.doctor.pk])
        payload = {
            "rating": 5,
            "comment": "Great doctor with lots of experience.",
        }

        self.client.post(url, data=payload)
        self.assertEqual(Review.objects.count(), 0)
