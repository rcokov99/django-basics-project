from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import Group

from common.forms import BootstrapFormMixin

from .constants import DOCTOR_GROUP_NAME, PATIENT_GROUP_NAME
from .models import AppUser


class AppUserRegistrationForm(BootstrapFormMixin, UserCreationForm):
    ROLE_CHOICES = [
        (PATIENT_GROUP_NAME, "Patient"),
        (DOCTOR_GROUP_NAME, "Doctor"),
    ]

    role = forms.ChoiceField(
        choices=ROLE_CHOICES,
        initial=PATIENT_GROUP_NAME,
        label="Register as",
        help_text="Select whether you are registering as a Patient or a Doctor.",
        error_messages={"required": "Please select a role."},
    )

    class Meta(UserCreationForm.Meta):
        model = AppUser
        fields = [
            "username",
            "email",
            "first_name",
            "last_name",
            "phone_number",
            "date_of_birth",
            "role",
        ]
        labels = {
            "username": "Username",
            "email": "Email address",
            "first_name": "First name",
            "last_name": "Last name",
            "phone_number": "Phone number",
            "date_of_birth": "Date of birth",
        }
        help_texts = {
            "username": "Letters, digits, and @/./+/-/_ only (up to 150 characters).",
            "email": "Used for account identification; must be unique.",
            "phone_number": "Optional—include country code if needed (e.g., +359 88 123 4567).",
            "date_of_birth": "Optional.",
        }
        error_messages = {
            "username": {
                "required": "Please enter a username.",
                "unique": "That username is already taken.",
            },
            "email": {
                "required": "Please enter an email address.",
                "unique": "An account with this email address already exists.",
            },
        }
        widgets = {
            "username": forms.TextInput(attrs={"placeholder": "Choose a username"}),
            "email": forms.EmailInput(attrs={"placeholder": "you@example.com"}),
            "first_name": forms.TextInput(attrs={"placeholder": "First name"}),
            "last_name": forms.TextInput(attrs={"placeholder": "Last name"}),
            "phone_number": forms.TextInput(attrs={"placeholder": "+359 88 123 4567"}),
            "date_of_birth": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True
        if "password1" in self.fields:
            self.fields["password1"].widget.attrs.setdefault("placeholder", "Create a strong password")
        if "password2" in self.fields:
            self.fields["password2"].widget.attrs.setdefault("placeholder", "Repeat your password")

    def save(self, commit=True):
        """Save the user and add them to the group for the chosen role."""
        user = super().save(commit=False)
        selected_group_name = self.cleaned_data["role"]
        if commit:
            user.save()
            group = Group.objects.get(name=selected_group_name)
            user.groups.add(group)
        return user


class AppUserLoginForm(BootstrapFormMixin, AuthenticationForm):
    error_messages = {
        "invalid_login": (
            "Incorrect username or password. Please try again."
        ),
        "inactive": "This account is inactive.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Username"
        self.fields["username"].widget.attrs.update(
            {"placeholder": "Enter your username"}
        )
        self.fields["password"].label = "Password"
        self.fields["password"].widget.attrs.update(
            {"placeholder": "Enter your password"}
        )