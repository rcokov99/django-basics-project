"""Template tags for rendering doctor cards and marking favorites."""

from django import template

register = template.Library()


@register.inclusion_tag("partials/doctor_card.html", takes_context=True)
def doctor_card(context, doctor):
    """Render a doctor summary card using partials/doctor_card.html and mark favorites."""
    favorite_ids = context.get("favorite_ids", ())
    return {
        "doctor": doctor,
        "is_favorite": doctor.pk in favorite_ids,
    }
