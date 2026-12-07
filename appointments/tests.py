from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.constants import PATIENT_GROUP_NAME
from appointments.exceptions import SlotUnavailableError
from appointments.models import Appointment
from specialists.models import Department, Doctor, Service

User = get_user_model()


class SlotUnavailableErrorTests(SimpleTestCase):
    def test_default_message(self):
        error = SlotUnavailableError()
        self.assertEqual(str(error), SlotUnavailableError.default_message)

    def test_custom_message(self):
        custom_message = "Dr. Petrov is already booked at 10:00."
        error = SlotUnavailableError(custom_message)
        self.assertEqual(str(error), custom_message)


class AppointmentValidationTests(TestCase):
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

        patients_group = Group.objects.get(name=PATIENT_GROUP_NAME)

        cls.patient_user = User.objects.create_user(
            username="appt_patient_one",
            email="appt_one@example.com",
            password="testpassword123",
        )
        cls.patient_user.groups.add(patients_group)

        cls.second_patient_user = User.objects.create_user(
            username="appt_patient_two",
            email="appt_two@example.com",
            password="testpassword123",
        )
        cls.second_patient_user.groups.add(patients_group)

        cls.doctor_user = User.objects.create_user(
            username="appt_doctor",
            email="appt_doctor@example.com",
            password="testpassword123",
        )
        cls.doctor = Doctor.objects.create(
            user=cls.doctor_user,
            full_name="Elena Koleva",
            specialty="Cardiologist",
            bio="Experienced cardiologist.",
            years_of_experience=10,
            department=cls.department,
        )
        cls.doctor.services.add(cls.service)

    def test_valid_future_appointment_succeeds(self):
        self.client.force_login(self.patient_user)
        future_dt = (timezone.localtime() + timedelta(days=7)).replace(
            hour=10, minute=0, second=0, microsecond=0
        )

        response = self.client.post(
            reverse("appointments:appointment-create"),
            data={
                "doctor": self.doctor.pk,
                "service": self.service.pk,
                "appointment_date_time": future_dt.strftime("%Y-%m-%dT%H:%M"),
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Appointment.objects.count(), 1)

    def test_past_appointment_rejected(self):
        self.client.force_login(self.patient_user)
        past_dt = (timezone.localtime() - timedelta(days=1)).replace(
            hour=10, minute=0, second=0, microsecond=0
        )

        response = self.client.post(
            reverse("appointments:appointment-create"),
            data={
                "doctor": self.doctor.pk,
                "service": self.service.pk,
                "appointment_date_time": past_dt.strftime("%Y-%m-%dT%H:%M"),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Appointment.objects.count(), 0)

    def test_conflicting_appointment_rejected(self):
        future_dt = (timezone.localtime() + timedelta(days=7)).replace(
            hour=10, minute=0, second=0, microsecond=0
        )
        Appointment.objects.create(
            doctor=self.doctor,
            service=self.service,
            patient=self.patient_user,
            appointment_date_time=future_dt,
        )

        self.client.force_login(self.second_patient_user)
        response = self.client.post(
            reverse("appointments:appointment-create"),
            data={
                "doctor": self.doctor.pk,
                "service": self.service.pk,
                "appointment_date_time": future_dt.strftime("%Y-%m-%dT%H:%M"),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Appointment.objects.count(), 1)
