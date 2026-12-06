from django.db import IntegrityError, transaction


class AppointmentConflictMixin:
    """Handles database integrity conflicts when creating or updating appointments."""

    conflict_message = (
        'This doctor is already booked at that time. Please choose another.'
    )

    def form_valid(self, form):
        try:
            with transaction.atomic():
                return super().form_valid(form)
        except IntegrityError:
            form.add_error(None, self.conflict_message)
            return self.form_invalid(form)