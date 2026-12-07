"""Mixins for the specialists app."""


class FavoriteIdsMixin:
    """Adds the current user's favorited doctor IDs to template context."""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        if user.is_authenticated:
            context["favorite_ids"] = set(user.favorite_doctors.values_list("pk", flat=True))
        else:
            context["favorite_ids"] = set()
        return context
