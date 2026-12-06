from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import CreateView, DeleteView, UpdateView

from common.mixins import OwnerRequiredMixin
from reviews.forms import ReviewForm
from reviews.mixins import ReviewConflictMixin
from reviews.models import Review
from specialists.models import Doctor


class ReviewCreateView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    ReviewConflictMixin,
    SuccessMessageMixin,
    CreateView,
):
    model = Review
    form_class = ReviewForm
    template_name = 'reviews/review_form.html'
    permission_required = 'reviews.add_review'
    success_message = 'Your review has been submitted.'

    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)
        self.doctor = get_object_or_404(Doctor, pk=kwargs['doctor_pk'])

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and self.has_permission():
            if self.doctor.user_id == request.user.pk:
                messages.error(request, 'You cannot submit a review for yourself.')
                return redirect('specialists:doctor-detail', pk=self.doctor.pk)

            if Review.objects.filter(doctor=self.doctor, author=request.user).exists():
                messages.error(request, 'You have already submitted a review for this doctor.')
                return redirect('specialists:doctor-detail', pk=self.doctor.pk)

        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.doctor = self.doctor
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['doctor'] = self.doctor
        return context

    def get_success_url(self):
        return reverse('specialists:doctor-detail', kwargs={'pk': self.doctor.pk})


class ReviewUpdateView(
    LoginRequiredMixin,
    OwnerRequiredMixin,
    SuccessMessageMixin,
    UpdateView,
):
    model = Review
    form_class = ReviewForm
    template_name = 'reviews/review_form.html'
    owner_field = 'author'
    context_object_name = 'review'
    success_message = 'Your review has been updated.'

    def get_queryset(self):
        return super().get_queryset().select_related('doctor')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['doctor'] = self.object.doctor
        return context

    def get_success_url(self):
        return reverse('specialists:doctor-detail', kwargs={'pk': self.object.doctor_id})


class ReviewDeleteView(LoginRequiredMixin, OwnerRequiredMixin, DeleteView):
    model = Review
    template_name = 'reviews/review_delete.html'
    owner_field = 'author'
    context_object_name = 'review'

    def get_queryset(self):
        return super().get_queryset().select_related('doctor')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Your review has been deleted.')
        return response

    def get_success_url(self):
        return reverse('specialists:doctor-detail', kwargs={'pk': self.object.doctor_id})
