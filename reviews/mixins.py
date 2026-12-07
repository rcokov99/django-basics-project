from django.db import IntegrityError, transaction

from .exceptions import ReviewAlreadyExistsError


class ReviewConflictMixin:
    """Handles database integrity conflicts when saving reviews."""

    def _save(self, form):
        try:
            with transaction.atomic():
                return super().form_valid(form)
        except IntegrityError as exc:
            raise ReviewAlreadyExistsError() from exc

    def form_valid(self, form):
        try:
            return self._save(form)
        except ReviewAlreadyExistsError as error:
            form.add_error(None, str(error))
            return self.form_invalid(form)
