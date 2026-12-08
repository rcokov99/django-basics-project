from django.contrib.auth.mixins import (
    LoginRequiredMixin,
    PermissionRequiredMixin,
)
from django.contrib.messages.views import SuccessMessageMixin
from django.db import transaction
from django.db.models import Q
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from appointments.forms import (
    AppointmentDeleteForm,
    AppointmentFilterForm,
    AppointmentForm,
)
from appointments.mixins import AppointmentConflictMixin
from appointments.models import Appointment
from appointments.tasks import send_appointment_confirmation
from common.mixins import OwnerRequiredMixin
from specialists.models import Doctor


class AppointmentListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    template_name = 'appointments/appointment_list.html'
    context_object_name = 'appointments'
    permission_required = 'appointments.view_appointment'
    paginate_by = 10

    def get_queryset(self):
        user = self.request.user
        queryset = Appointment.objects.select_related('doctor', 'service', 'patient')

        if not user.is_superuser:
            queryset = queryset.filter(Q(patient=user) | Q(doctor__user=user))

        self.filter_form = AppointmentFilterForm(self.request.GET)
        if self.filter_form.is_valid():
            doctor = self.filter_form.cleaned_data.get('doctor')
            status = self.filter_form.cleaned_data.get('status')

            if doctor:
                queryset = queryset.filter(doctor=doctor)
            if status == 'upcoming':
                queryset = queryset.upcoming()
            elif status == 'past':
                queryset = queryset.past()

        return queryset.order_by('appointment_date_time')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        query_params = self.request.GET.copy()
        query_params.pop('page', None)

        context['form'] = self.filter_form
        context['querystring'] = query_params.urlencode()
        context['now'] = timezone.now()
        return context


class AppointmentCreateView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    AppointmentConflictMixin,
    SuccessMessageMixin,
    CreateView,
):
    model = Appointment
    form_class = AppointmentForm
    template_name = 'appointments/appointment_form.html'
    permission_required = 'appointments.add_appointment'
    success_message = 'Appointment booked successfully.'
    success_url = reverse_lazy('appointments:appointment-list')

    def get_initial(self):
        initial = super().get_initial().copy()
        doctor_id = self.request.GET.get('doctor')
        service_id = self.request.GET.get('service')

        if doctor_id and doctor_id.isdigit():
            initial['doctor'] = doctor_id
        if service_id and service_id.isdigit():
            initial['service'] = service_id

        return initial

    def form_valid(self, form):
        form.instance.patient = self.request.user
        response = super().form_valid(form)
        if self.object is not None:
            appointment_pk = self.object.pk
            transaction.on_commit(
                lambda: send_appointment_confirmation.delay(appointment_pk)
            )
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['doctors_exist'] = Doctor.objects.exists()
        return context


class AppointmentUpdateView(
    LoginRequiredMixin,
    OwnerRequiredMixin,
    AppointmentConflictMixin,
    SuccessMessageMixin,
    UpdateView,
):
    model = Appointment
    form_class = AppointmentForm
    template_name = 'appointments/appointment_form.html'
    owner_field = 'patient'
    context_object_name = 'appointment'
    success_message = 'Appointment updated successfully.'
    success_url = reverse_lazy('appointments:appointment-list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['doctors_exist'] = Doctor.objects.exists()
        return context


class AppointmentDeleteView(LoginRequiredMixin, OwnerRequiredMixin, DeleteView):
    model = Appointment
    form_class = AppointmentDeleteForm
    template_name = 'appointments/appointment_delete.html'
    owner_field = 'patient'
    context_object_name = 'appointment'
    success_url = reverse_lazy('appointments:appointment-list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['instance'] = self.object
        return kwargs
