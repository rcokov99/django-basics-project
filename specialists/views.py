from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Avg, Count, F, Prefetch, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView, View

from appointments.models import Appointment
from common.mixins import OwnerRequiredMixin
from specialists.forms import (
    DepartmentForm,
    DoctorDeleteForm,
    DoctorFilterForm,
    DoctorForm,
    ServiceForm,
)
from specialists.mixins import FavoriteIdsMixin
from specialists.models import Department, Doctor, Service


class DoctorListView(FavoriteIdsMixin, ListView):
    model = Doctor
    template_name = 'specialists/doctor_list.html'
    context_object_name = 'doctors'
    paginate_by = 6

    SORT_MAPPING = {
        'experience': ('-years_of_experience', 'full_name'),
        'rating': (F('avg_rating').desc(nulls_last=True), 'full_name'),
        'name': ('full_name',),
    }

    def get_queryset(self):
        queryset = Doctor.objects.select_related('department', 'user').annotate(
            avg_rating=Avg('reviews__rating')
        )
        self.filter_form = DoctorFilterForm(self.request.GET or None)

        order_expressions = ('full_name',)
        if self.filter_form.is_valid():
            search_query = (self.filter_form.cleaned_data.get('q') or '').strip()
            department = self.filter_form.cleaned_data.get('department')
            sort_by = self.filter_form.cleaned_data.get('sort') or ''

            if search_query:
                queryset = queryset.filter(
                    Q(full_name__icontains=search_query)
                    | Q(specialty__icontains=search_query)
                )

            if department:
                queryset = queryset.filter(department=department)

            order_expressions = self.SORT_MAPPING.get(sort_by, ('full_name',))

        return queryset.order_by(*order_expressions)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        query_params = self.request.GET.copy()
        query_params.pop('page', None)

        context['form'] = self.filter_form
        context['querystring'] = query_params.urlencode()
        return context


class DoctorDetailView(DetailView):
    model = Doctor
    template_name = 'specialists/doctor_detail.html'
    context_object_name = 'doctor'

    def get_queryset(self):
        upcoming_appointments = Appointment.objects.upcoming().order_by('appointment_date_time')
        return Doctor.objects.select_related('department', 'user').prefetch_related(
            'services',
            'reviews__author',
            Prefetch('appointments', queryset=upcoming_appointments),
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context['is_favorite'] = (
                user.is_authenticated
                and self.object.favorited_by.filter(pk=user.pk).exists()
        )
        return context


class DoctorCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Doctor
    form_class = DoctorForm
    template_name = 'specialists/doctor_form.html'
    permission_required = 'specialists.add_doctor'
    permission_denied_message = 'You do not have permission to create a doctor profile.'

    def get_initial(self):
        initial = super().get_initial()
        full_name = self.request.user.get_full_name()
        if full_name:
            initial['full_name'] = full_name

        department_id = self.request.GET.get('department')
        if department_id and department_id.isdigit():
            initial['department'] = department_id

        return initial

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and hasattr(request.user, 'doctor_profile'):
            messages.info(request, 'You already have a doctor profile; redirecting to edit.')
            return redirect('specialists:doctor-edit', pk=request.user.doctor_profile.pk)
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['departments_exist'] = Department.objects.exists()
        context['services_exist'] = Service.objects.exists()
        return context


class DoctorUpdateView(LoginRequiredMixin, OwnerRequiredMixin, UpdateView):
    model = Doctor
    form_class = DoctorForm
    template_name = 'specialists/doctor_form.html'
    context_object_name = 'doctor'
    owner_field = 'user'
    permission_denied_message = 'You do not have permission to edit this doctor profile.'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['departments_exist'] = Department.objects.exists()
        context['services_exist'] = Service.objects.exists()
        return context


class DoctorDeleteView(LoginRequiredMixin, OwnerRequiredMixin, DeleteView):
    model = Doctor
    form_class = DoctorDeleteForm
    template_name = 'specialists/doctor_delete.html'
    context_object_name = 'doctor'
    owner_field = 'user'
    permission_denied_message = 'You do not have permission to delete this doctor profile.'
    success_url = reverse_lazy('specialists:doctor-list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['instance'] = self.object
        return kwargs


class DepartmentListView(ListView):
    template_name = 'specialists/department_list.html'
    context_object_name = 'departments'
    paginate_by = 9

    def get_queryset(self):
        return Department.objects.annotate(doctor_total=Count('doctors')).order_by('name')


class DepartmentCreateView(LoginRequiredMixin, PermissionRequiredMixin, SuccessMessageMixin, CreateView):
    model = Department
    form_class = DepartmentForm
    template_name = 'specialists/department_form.html'
    permission_required = 'specialists.add_department'
    success_url = reverse_lazy('specialists:department-list')
    success_message = 'Department "%(name)s" was created successfully.'


class ServiceListView(ListView):
    model = Service
    template_name = 'specialists/service_list.html'
    context_object_name = 'services'
    paginate_by = 10

    def get_queryset(self):
        return Service.objects.annotate(doctor_total=Count('doctors')).order_by('name')


class ServiceDetailView(DetailView):
    model = Service
    template_name = 'specialists/service_detail.html'
    context_object_name = 'service'

    def get_queryset(self):
        return Service.objects.prefetch_related('doctors')


class ServiceCreateView(LoginRequiredMixin, PermissionRequiredMixin, SuccessMessageMixin, CreateView):
    model = Service
    form_class = ServiceForm
    template_name = 'specialists/service_form.html'
    permission_required = 'specialists.add_service'
    success_url = reverse_lazy('specialists:service-list')
    success_message = 'Service "%(name)s" was created successfully.'


class FavoriteToggleView(LoginRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        doctor = get_object_or_404(Doctor, pk=pk)
        if doctor.user_id == request.user.pk:
            messages.error(request, "You can't add your own listing to your favorites.")
            return redirect("specialists:doctor-detail", pk=doctor.pk)

        if doctor.favorited_by.filter(pk=request.user.pk).exists():
            doctor.favorited_by.remove(request.user)
            messages.info(request, "Removed from your favorites.")
        else:
            doctor.favorited_by.add(request.user)
            messages.success(request, "Added to your favorites.")
        return redirect("specialists:doctor-detail", pk=doctor.pk)


class FavoriteListView(LoginRequiredMixin, ListView):
    model = Doctor
    template_name = "specialists/favorite_list.html"
    context_object_name = "doctors"
    paginate_by = 6

    def get_queryset(self):
        return (
            self.request.user.favorite_doctors.select_related("department", "user")
            .annotate(avg_rating=Avg("reviews__rating"))
            .order_by("full_name")
        )
