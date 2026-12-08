from django.contrib import admin

from .models import Appointment, NotificationLog


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("doctor", "service", "patient", "appointment_date_time")


@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    list_display = ("appointment", "success", "sent_at")
    list_filter = ("success", "sent_at")
    list_select_related = (
        "appointment__doctor",
        "appointment__patient",
        "appointment__service",
    )
    search_fields = (
        "appointment__patient__username",
        "appointment__doctor__full_name",
        "error",
    )
