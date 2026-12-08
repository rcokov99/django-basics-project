import logging

from celery import shared_task
from django.conf import settings
from django.core.mail import EmailMessage
from django.utils import timezone

from appointments.models import Appointment, NotificationLog

logger = logging.getLogger(__name__)


@shared_task
def send_appointment_confirmation(appointment_id):
    """Send an appointment confirmation email and record the result in NotificationLog."""
    appointment = (
        Appointment.objects.select_related("patient", "doctor", "service")
        .filter(pk=appointment_id)
        .first()
    )
    if appointment is None:
        logger.warning(
            "Appointment #%s not found; skipping confirmation email.",
            appointment_id,
        )
        return

    recipient_email = (appointment.patient.email or "").strip()
    if not recipient_email:
        NotificationLog.objects.create(
            appointment=appointment,
            success=False,
            error="Patient has no email address.",
        )
        return

    patient_name = appointment.patient.get_full_name() or appointment.patient.username
    local_dt = timezone.localtime(appointment.appointment_date_time)
    formatted_dt = local_dt.strftime("%Y-%m-%d at %H:%M")
    subject = (
        f"Appointment Confirmation: {appointment.service.name} "
        f"with Dr. {appointment.doctor.full_name}"
    )
    body = (
        f"Hello {patient_name},\n\n"
        f"Your appointment has been confirmed:\n"
        f"- Doctor: Dr. {appointment.doctor.full_name}\n"
        f"- Service: {appointment.service.name}\n"
        f"- Date & Time: {formatted_dt}\n\n"
        f"Thank you,\n"
        f"MedCentral"
    )

    try:
        email = EmailMessage(
            subject=subject,
            body=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient_email],
        )
        email.send(fail_silently=False)
    except Exception as exc:
        logger.exception(
            "Failed to send confirmation email for appointment #%s",
            appointment_id,
        )
        NotificationLog.objects.create(
            appointment=appointment,
            success=False,
            error=str(exc),
        )
        return

    NotificationLog.objects.create(
        appointment=appointment,
        success=True,
        error="",
    )
    logger.info(
        "Sent confirmation email for appointment #%s to %s.",
        appointment_id,
        recipient_email,
    )
