from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models


phone_validator = RegexValidator(
    regex=r"^\+?[0-9\s\-()]{7,20}$",
    message="Enter a valid phone number (7–20 characters, optional leading +, spaces, hyphens, or parentheses).",
)


class AppUser(AbstractUser):
    email = models.EmailField(
        unique=True,
        error_messages={
            "unique": "An account with this email address already exists.",
        },
    )
    phone_number = models.CharField(
        max_length=20,
        validators=[phone_validator],
        blank=True,
        help_text="Optional contact phone number.",
    )
    date_of_birth = models.DateField(
        null=True,
        blank=True,
    )
    profile_picture = models.ImageField(
        upload_to="avatars/",
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ["username"]

    def __str__(self):
        full_name = self.get_full_name().strip()
        return full_name if full_name else self.username
