"""Custom exceptions for the reviews app."""


class ReviewAlreadyExistsError(Exception):
    """Raised when a user has already submitted a review for the doctor."""

    default_message = 'You have already submitted a review for this doctor.'

    def __init__(self, message=None):
        super().__init__(message or self.default_message)
