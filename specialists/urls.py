from django.urls import path
from specialists.views import (
    DepartmentCreateView,
    DepartmentListView,
    DoctorCreateView,
    DoctorDeleteView,
    DoctorDetailView,
    DoctorListView,
    DoctorUpdateView,
    FavoriteListView,
    FavoriteToggleView,
    ServiceCreateView,
    ServiceDetailView,
    ServiceListView,
)

app_name = 'specialists'

urlpatterns = [
    path('doctors/', DoctorListView.as_view(), name='doctor-list'),
    path('doctors/add/', DoctorCreateView.as_view(), name='doctor-create'),
    path('doctors/<int:pk>/', DoctorDetailView.as_view(), name='doctor-detail'),
    path('doctors/<int:pk>/edit/', DoctorUpdateView.as_view(), name='doctor-edit'),
    path('doctors/<int:pk>/delete/', DoctorDeleteView.as_view(), name='doctor-delete'),
    path('doctors/<int:pk>/favorite/', FavoriteToggleView.as_view(), name='doctor-favorite-toggle'),

    path('favorites/', FavoriteListView.as_view(), name='favorite-list'),

    path('departments/', DepartmentListView.as_view(), name='department-list'),
    path('departments/add/', DepartmentCreateView.as_view(), name='department-create'),

    path('services/', ServiceListView.as_view(), name='service-list'),
    path('services/add/', ServiceCreateView.as_view(), name='service-create'),
    path('services/<int:pk>/', ServiceDetailView.as_view(), name='service-detail'),
]