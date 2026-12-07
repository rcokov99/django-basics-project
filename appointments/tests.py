from django.test import SimpleTestCase

from appointments.exceptions import SlotUnavailableError


class SlotUnavailableErrorTests(SimpleTestCase):
    def test_default_message(self):
        error = SlotUnavailableError()
        self.assertEqual(str(error), SlotUnavailableError.default_message)

    def test_custom_message(self):
        custom_message = "Dr. Petrov is already booked at 10:00."
        error = SlotUnavailableError(custom_message)
        self.assertEqual(str(error), custom_message)
