"""Custom exceptions for the appointments app."""


class SlotUnavailableError(Exception):
    """Raised when the chosen doctor and time slot is already taken."""

    default_message = (
        'This doctor is already booked at that time. Please choose another.'
    )

    def __init__(self, message=None):
        super().__init__(message or self.default_message)
