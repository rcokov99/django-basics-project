from django.contrib import admin
from .models import Department, Doctor, Service


admin.site.register(Department)
admin.site.register(Service)


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'specialty', 'department', 'user')
