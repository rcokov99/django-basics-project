from django.urls import path

from . import views

app_name = "api"

urlpatterns = [
    path("doctors/", views.DoctorListAPIView.as_view(), name="doctor-list"),
    path("doctors/<int:pk>/", views.DoctorDetailAPIView.as_view(), name="doctor-detail"),
    path("services/", views.ServiceListAPIView.as_view(), name="service-list"),
    path(
        "appointments/",
        views.AppointmentListCreateAPIView.as_view(),
        name="appointment-list",
    ),
    path(
        "appointments/<int:pk>/",
        views.AppointmentDetailAPIView.as_view(),
        name="appointment-detail",
    ),
]
