from django.db import IntegrityError, transaction


class ReviewConflictMixin:
    """Handles database integrity conflicts when saving reviews."""

    conflict_message = 'You have already submitted a review for this doctor.'

    def form_valid(self, form):
        try:
            with transaction.atomic():
                return super().form_valid(form)
        except IntegrityError:
            form.add_error(None, self.conflict_message)
            return self.form_invalid(form)