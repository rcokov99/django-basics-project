"""Custom exceptions for the appointments app."""


class SlotUnavailableError(Exception):
    """Raised when the chosen doctor and time slot is already taken."""

    default_message = (
        'This doctor is already booked at this date and time. Please choose a different time.'
    )

    def __init__(self, message=None):
        super().__init__(message or self.default_message)
