from django.db import transaction
from django.db.models import Avg, Q
from rest_framework import generics
from rest_framework.permissions import AllowAny

from appointments.models import Appointment
from appointments.tasks import send_appointment_confirmation
from specialists.models import Doctor, Service
from .permissions import CanBookAppointments, IsAppointmentParticipantOrPatientOwner
from .serializers import AppointmentSerializer, DoctorSerializer, ServiceSerializer


class DoctorQuerysetMixin:
    """Provide a doctor queryset annotated with average review rating."""

    def get_queryset(self):
        return (
            Doctor.objects.select_related("department")
            .prefetch_related("services")
            .annotate(avg_rating=Avg("reviews__rating"))
            .order_by("full_name")
        )


class DoctorListAPIView(DoctorQuerysetMixin, generics.ListAPIView):
    """List paginated doctors with department, services, and average rating."""

    serializer_class = DoctorSerializer
    permission_classes = [AllowAny]


class DoctorDetailAPIView(DoctorQuerysetMixin, generics.RetrieveAPIView):
    """Retrieve details for a single doctor."""

    serializer_class = DoctorSerializer
    permission_classes = [AllowAny]


class ServiceListAPIView(generics.ListAPIView):
    """List available medical services ordered by name."""

    queryset = Service.objects.order_by("name")
    serializer_class = ServiceSerializer
    permission_classes = [AllowAny]


class UserAppointmentsMixin:
    """Scope appointment querysets to the requesting user or all for superusers."""

    def get_queryset(self):
        queryset = Appointment.objects.select_related(
            "doctor", "service", "patient"
        ).order_by("appointment_date_time")
        user = self.request.user
        if user.is_superuser:
            return queryset
        return queryset.filter(Q(patient=user) | Q(doctor__user=user))


class AppointmentListCreateAPIView(UserAppointmentsMixin, generics.ListCreateAPIView):
    """List accessible appointments and allow permitted users to book new ones."""

    serializer_class = AppointmentSerializer
    permission_classes = [CanBookAppointments]

    def perform_create(self, serializer):
        appointment = serializer.save(patient=self.request.user)
        appointment_pk = appointment.pk
        transaction.on_commit(
            lambda: send_appointment_confirmation.delay(appointment_pk)
        )


class AppointmentDetailAPIView(
    UserAppointmentsMixin, generics.RetrieveUpdateDestroyAPIView
):
    """Retrieve, update, or delete an appointment based on participant/owner rules."""

    serializer_class = AppointmentSerializer
    permission_classes = [CanBookAppointments, IsAppointmentParticipantOrPatientOwner]
