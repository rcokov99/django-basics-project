from django.urls import path
from reviews.views import review_create_view

app_name = 'reviews'

urlpatterns = [
    path('add/<int:doctor_pk>/', review_create_view, name='review-create'),
]