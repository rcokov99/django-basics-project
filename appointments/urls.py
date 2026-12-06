from django.urls import path
from appointments.views import (
    AppointmentCreateView,
    AppointmentDeleteView,
    AppointmentListView,
    AppointmentUpdateView,
)

app_name = 'appointments'

urlpatterns = [
    path('', AppointmentListView.as_view(), name='appointment-list'),
    path('add/', AppointmentCreateView.as_view(), name='appointment-create'),
    path('<int:pk>/edit/', AppointmentUpdateView.as_view(), name='appointment-edit'),
    path('<int:pk>/delete/', AppointmentDeleteView.as_view(), name='appointment-delete'),
]
