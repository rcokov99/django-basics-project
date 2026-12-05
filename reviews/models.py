from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from specialists.models import Doctor


class Review(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='reviews')
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reviews',
    )
    rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Rate from 1 to 5 stars",
    )
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['doctor', 'author'],
                name='unique_doctor_review_per_author',
                violation_error_message="You have already submitted a review for this doctor.",
            ),
        ]

    def __str__(self):
        return f"{self.author} - {self.rating} Stars for {self.doctor}"