from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


class MedCentralAPITests(APITestCase):
    def test_anonymous_can_list_doctors(self):
        response = self.client.get(reverse("api:doctor-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_anonymous_cannot_list_appointments(self):
        response = self.client.get(reverse("api:appointment-list"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
