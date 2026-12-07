from django.db.models import Avg, F
from django.views.generic import TemplateView

from appointments.models import Appointment
from specialists.mixins import FavoriteIdsMixin
from specialists.models import Department, Doctor


class HomeView(FavoriteIdsMixin, TemplateView):
    """Landing page with site statistics and the top rated doctors."""

    template_name = 'common/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['doctor_count'] = Doctor.objects.count()
        context['department_count'] = Department.objects.count()
        context['appointment_count'] = Appointment.objects.count()
        context['top_doctors'] = (
            Doctor.objects
            .select_related('department', 'user')
            .annotate(avg_rating=Avg('reviews__rating'))
            .order_by(F('avg_rating').desc(nulls_last=True), '-years_of_experience', 'full_name')[:3]
        )
        return context
