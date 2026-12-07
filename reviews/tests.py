from django.test import SimpleTestCase

from reviews.exceptions import ReviewAlreadyExistsError


class ReviewAlreadyExistsErrorTests(SimpleTestCase):
    def test_default_message(self):
        error = ReviewAlreadyExistsError()
        self.assertEqual(str(error), ReviewAlreadyExistsError.default_message)

    def test_custom_message(self):
        custom_message = "You already reviewed Dr. Petrov."
        error = ReviewAlreadyExistsError(custom_message)
        self.assertEqual(str(error), custom_message)
