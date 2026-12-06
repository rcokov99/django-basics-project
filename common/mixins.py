from django.contrib.auth.mixins import UserPassesTestMixin


class OwnerRequiredMixin(UserPassesTestMixin):
    """Allows access only to the object owner (via owner_field) or a superuser."""

    owner_field: str = 'user'

    def test_func(self):
        user = self.request.user
        if not user.is_authenticated:
            return False
        if user.is_superuser:
            return True
        obj = self.get_object()
        return getattr(obj, f'{self.owner_field}_id', None) == user.pk