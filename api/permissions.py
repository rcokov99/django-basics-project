from rest_framework import permissions


class CanBookAppointments(permissions.BasePermission):
    """Allow authenticated users to read, and require add_appointment for write methods."""

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.method in permissions.SAFE_METHODS:
            return True

        return request.user.has_perm("appointments.add_appointment")


class IsAppointmentParticipantOrPatientOwner(permissions.BasePermission):
    """Allow doctors read access to their appointments; allow patients and superusers to manage."""

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.user.is_superuser or obj.patient_id == request.user.pk:
            return True

        if request.method in permissions.SAFE_METHODS:
            return obj.doctor.user_id == request.user.pk

        return False
