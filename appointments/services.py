"""Shared domain helpers for appointment scheduling and overlap detection."""

from datetime import timedelta

from django.utils import timezone

from .models import Appointment


def find_overlapping_appointment(doctor, start, service, exclude_pk=None):
    """Return an existing Appointment for doctor that overlaps [start, end), or None."""
    end = start + timedelta(minutes=service.duration_minutes)

    queryset = (
        Appointment.objects.filter(doctor=doctor, appointment_date_time__lt=end)
        .select_related("service")
    )
    if exclude_pk is not None:
        queryset = queryset.exclude(pk=exclude_pk)

    for existing in queryset:
        # Exact same start time is handled by the model's unique constraint.
        if existing.appointment_date_time == start:
            continue
        if start < existing.end_date_time and end > existing.appointment_date_time:
            return existing

    return None


def conflict_message(doctor, existing):
    """Build a consistent overlap error message using local start and end times."""
    start_local = timezone.localtime(existing.appointment_date_time).strftime("%H:%M")
    end_local = timezone.localtime(existing.end_date_time).strftime("%H:%M")
    return (
        f"{doctor.full_name} already has an overlapping appointment scheduled "
        f"from {start_local} to {end_local}."
    )
