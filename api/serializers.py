from datetime import time

from django.utils import timezone
from rest_framework import serializers

from appointments.models import Appointment
from specialists.models import Doctor, Service

from appointments.services import conflict_message, find_overlapping_appointment


class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = [
            "id",
            "name",
            "description",
            "price",
            "duration_minutes",
        ]


class DoctorSerializer(serializers.ModelSerializer):
    department = serializers.CharField(source="department.name", read_only=True)
    services = ServiceSerializer(many=True, read_only=True)
    average_rating = serializers.FloatField(source="avg_rating", read_only=True)

    class Meta:
        model = Doctor
        fields = [
            "id",
            "full_name",
            "specialty",
            "bio",
            "years_of_experience",
            "department",
            "services",
            "average_rating",
        ]


class AppointmentSerializer(serializers.ModelSerializer):
    patient = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Appointment
        fields = [
            "id",
            "doctor",
            "service",
            "patient",
            "appointment_date_time",
        ]

    def validate_appointment_date_time(self, value):
        if value < timezone.now():
            raise serializers.ValidationError("Appointment date and time cannot be in the past.")

        local_time = timezone.localtime(value).time()
        if local_time < time(8, 0) or local_time > time(17, 0):
            raise serializers.ValidationError(
                "Appointments must be scheduled between 08:00 and 17:00."
            )

        return value

    def validate(self, attrs):
        doctor = attrs.get("doctor", getattr(self.instance, "doctor", None))
        service = attrs.get("service", getattr(self.instance, "service", None))
        start = attrs.get(
            "appointment_date_time",
            getattr(self.instance, "appointment_date_time", None),
        )

        if doctor and service and not doctor.services.filter(pk=service.pk).exists():
            raise serializers.ValidationError(
                {"service": "This doctor does not offer the selected service."}
            )

        if doctor and service and start:
            exclude_pk = self.instance.pk if self.instance else None
            existing = find_overlapping_appointment(
                doctor=doctor,
                start=start,
                service=service,
                exclude_pk=exclude_pk,
            )
            if existing is not None:
                raise serializers.ValidationError(
                    {"appointment_date_time": conflict_message(doctor, existing)}
                )

        return attrs
