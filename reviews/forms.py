from django import forms
from common.forms import BootstrapFormMixin
from reviews.models import Review


class ReviewForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'comment']
        labels = {
            'rating': 'Rating',
            'comment': 'Comment',
        }
        help_texts = {
            'rating': 'Rate your experience from 1 to 5 stars.',
            'comment': 'Write a detailed comment about your visit.',
        }
        widgets = {
            'rating': forms.Select(
                choices=[('', 'Select a rating')] + [(i, f"{i} Star{'s' if i > 1 else ''}") for i in range(1, 6)],
            ),
            'comment': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Share your experience with this doctor...',
            }),
        }
        error_messages = {
            'rating': {
                'required': 'Please select a rating.',
            },
            'comment': {
                'required': 'Please enter a review comment.',
            },
        }

    def clean_comment(self):
        comment = self.cleaned_data.get('comment')
        if comment and len(comment.strip()) < 10:
            raise forms.ValidationError('Comment must be at least 10 characters long.')
        return comment.strip()