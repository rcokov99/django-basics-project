from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from specialists.models import Doctor, Service


class AppointmentQuerySet(models.QuerySet):
    def upcoming(self):
        return self.filter(appointment_date_time__gte=timezone.now())

    def past(self):
        return self.filter(appointment_date_time__lt=timezone.now())


class Appointment(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='appointments')
    service = models.ForeignKey(Service, on_delete=models.PROTECT, related_name='appointments')
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='appointments',
    )
    appointment_date_time = models.DateTimeField()

    objects = AppointmentQuerySet.as_manager()

    class Meta:
        ordering = ['appointment_date_time']
        constraints = [
            models.UniqueConstraint(
                fields=['doctor', 'appointment_date_time'],
                name='unique_doctor_slot',
            ),
        ]

    def __str__(self):
        return (
            f"{self.patient} - {self.doctor} ({self.service.name}) "
            f"at {self.appointment_date_time.strftime('%Y-%m-%d %H:%M')}"
        )

    @property
    def end_date_time(self):
        """Return the scheduled end time based on the service duration."""
        return self.appointment_date_time + timedelta(
            minutes=self.service.duration_minutes
        )
