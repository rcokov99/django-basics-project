from django.db import IntegrityError, transaction

from .exceptions import SlotUnavailableError


class AppointmentConflictMixin:
    """Handles database integrity conflicts when creating or updating appointments."""

    def _save(self, form):
        try:
            with transaction.atomic():
                return super().form_valid(form)
        except IntegrityError as exc:
            raise SlotUnavailableError() from exc

    def form_valid(self, form):
        try:
            return self._save(form)
        except SlotUnavailableError as error:
            form.add_error(None, str(error))
            return self.form_invalid(form)
