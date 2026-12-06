from django.urls import path

from reviews.views import (
    ReviewCreateView,
    ReviewDeleteView,
    ReviewUpdateView,
)

app_name = 'reviews'

urlpatterns = [
    path('add/<int:doctor_pk>/', ReviewCreateView.as_view(), name='review-create'),
    path('<int:pk>/edit/', ReviewUpdateView.as_view(), name='review-edit'),
    path('<int:pk>/delete/', ReviewDeleteView.as_view(), name='review-delete'),
]