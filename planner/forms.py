from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Destination, PackageDay


INTEREST_CHOICES = [
    ("", "Select one"),
    ("beach", "Beach"),
    ("hill", "Hill"),
    ("heritage", "Heritage"),
    ("adventure", "Adventure"),
    ("city", "City"),
]

PACE_CHOICES = [
    ("relaxed", "Relaxed"),
    ("balanced", "Balanced"),
    ("fast", "Fast"),
]


class PlannerForm(forms.Form):
    budget = forms.IntegerField(
        min_value=1000,
        label="Total budget (INR)",
        widget=forms.NumberInput(attrs={"min": 1000, "step": 500, "placeholder": "e.g. 15000"}),
        required=False,
    )
    days = forms.IntegerField(
        min_value=1,
        max_value=10,
        label="Trip duration (days)",
        widget=forms.NumberInput(attrs={"min": 1, "max": 10, "placeholder": "e.g. 4"}),
        required=False,
    )
    interest = forms.ChoiceField(
        choices=INTEREST_CHOICES,
        label="Interest type",
        widget=forms.Select(),
    )
    pace = forms.ChoiceField(
        choices=PACE_CHOICES,
        label="Travel pace",
        widget=forms.Select(),
        initial="balanced",
    )

    def clean(self):
        cleaned = super().clean()
        budget = cleaned.get("budget")
        days = cleaned.get("days")
        if not budget and not days:
            raise forms.ValidationError("Provide a total budget or the number of days.")
        return cleaned


class SignUpForm(UserCreationForm):
    first_name = forms.CharField(max_length=30, required=False)
    last_name = forms.CharField(max_length=30, required=False)
    email = forms.EmailField(required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email", "password1", "password2")


class DestinationForm(forms.ModelForm):
    class Meta:
        model = Destination
        fields = (
            "name",
            "interest_type",
            "base_cost_per_day",
            "ideal_days",
            "pace",
            "travel_mode",
            "highlights",
            "hotel_name",
            "hotel_price_per_night",
            "hotel_rating",
            "food_tips",
            "safety_tips",
            "active",
        )
        widgets = {
            "highlights": forms.Textarea(attrs={"rows": 2}),
            "food_tips": forms.Textarea(attrs={"rows": 2}),
            "safety_tips": forms.Textarea(attrs={"rows": 2}),
        }


class PackageDayForm(forms.ModelForm):
    day_number = forms.IntegerField(min_value=1)

    def __init__(self, *args, destination=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.destination = destination

    def clean_day_number(self):
        day_number = self.cleaned_data["day_number"]
        if self.destination and day_number > self.destination.ideal_days:
            raise forms.ValidationError("Day number exceeds the package duration.")
        if self.destination:
            existing = PackageDay.objects.filter(
                destination=self.destination, day_number=day_number
            )
            if self.instance and self.instance.pk:
                existing = existing.exclude(pk=self.instance.pk)
            if existing.exists():
                raise forms.ValidationError("That day number is already defined.")
        return day_number

    class Meta:
        model = PackageDay
        fields = ("day_number", "title", "description", "is_starred")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 2}),
        }
