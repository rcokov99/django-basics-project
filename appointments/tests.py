from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import mail
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.constants import PATIENT_GROUP_NAME
from appointments.exceptions import SlotUnavailableError
from appointments.models import Appointment, NotificationLog
from appointments.tasks import send_appointment_confirmation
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


class ConfirmationTaskTests(TestCase):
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

        cls.patient_with_email = User.objects.create_user(
            username="task_patient_email",
            email="task_patient@example.com",
            password="testpassword123",
        )
        cls.patient_with_email.groups.add(patients_group)

        cls.patient_no_email = User.objects.create_user(
            username="task_patient_no_email",
            email="",
            password="testpassword123",
        )
        cls.patient_no_email.groups.add(patients_group)

        cls.doctor_user = User.objects.create_user(
            username="task_doctor",
            email="task_doctor@example.com",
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

        future_dt = (timezone.localtime() + timedelta(days=7)).replace(
            hour=10, minute=0, second=0, microsecond=0
        )
        cls.appointment = Appointment.objects.create(
            doctor=cls.doctor,
            service=cls.service,
            patient=cls.patient_with_email,
            appointment_date_time=future_dt,
        )

    def test_sends_confirmation_email_and_logs_success(self):
        send_appointment_confirmation(self.appointment.pk)

        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(self.doctor.full_name, mail.outbox[0].subject)

        logs = NotificationLog.objects.filter(appointment=self.appointment)
        self.assertEqual(logs.count(), 1)
        self.assertTrue(logs.first().success)

    def test_patient_without_email_logs_failure(self):
        future_dt = (timezone.localtime() + timedelta(days=8)).replace(
            hour=11, minute=0, second=0, microsecond=0
        )
        no_email_appointment = Appointment.objects.create(
            doctor=self.doctor,
            service=self.service,
            patient=self.patient_no_email,
            appointment_date_time=future_dt,
        )

        send_appointment_confirmation(no_email_appointment.pk)

        self.assertEqual(len(mail.outbox), 0)

        logs = NotificationLog.objects.filter(appointment=no_email_appointment)
        self.assertEqual(logs.count(), 1)
        log = logs.first()
        self.assertFalse(log.success)
        self.assertIn("no email", log.error.lower())
