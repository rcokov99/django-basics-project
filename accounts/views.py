from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, UpdateView

from appointments.models import Appointment
from reviews.models import Review

from .forms import AppUserRegistrationForm, ProfileForm

User = get_user_model()


class RegisterView(CreateView):
    form_class = AppUserRegistrationForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("accounts:login")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("home")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Account created successfully. You can now log in.")
        return response


class ProfileView(LoginRequiredMixin, DetailView):
    model = User
    template_name = "accounts/profile.html"
    context_object_name = "profile_user"

    def get_object(self, queryset=None):
        return self.request.user

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.object
        is_patient = user.has_perm("appointments.add_appointment")
        doctor_profile = getattr(user, "doctor_profile", None)
        context["doctor_profile"] = doctor_profile
        context["is_patient"] = is_patient

        if doctor_profile is not None:
            context["upcoming_appointments"] = (
                Appointment.objects.upcoming()
                .filter(doctor=doctor_profile)
                .select_related("patient", "service")[:5]
            )
            context["profile_reviews"] = (
                Review.objects.filter(doctor=doctor_profile)
                .select_related("author")[:5]
            )
        elif is_patient:
            context["upcoming_appointments"] = (
                Appointment.objects.upcoming()
                .filter(patient=user)
                .select_related("doctor", "service")[:5]
            )
            context["profile_reviews"] = (
                Review.objects.filter(author=user)
                .select_related("doctor")[:5]
            )
        else:
            context["upcoming_appointments"] = []
            context["profile_reviews"] = []

        return context


class ProfileUpdateView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    model = User
    form_class = ProfileForm
    template_name = "accounts/profile_form.html"
    context_object_name = "profile_user"
    success_message = "Your profile has been updated."
    success_url = reverse_lazy("accounts:profile")

    def get_object(self, queryset=None):
        return self.request.user
