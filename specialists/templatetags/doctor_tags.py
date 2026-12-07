"""Template tags for rendering doctor cards."""

from django import template

register = template.Library()


@register.inclusion_tag("partials/doctor_card.html")
def doctor_card(doctor):
    """Render a doctor summary card using partials/doctor_card.html."""
    return {"doctor": doctor}