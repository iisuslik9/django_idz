from django import forms
from django.utils import timezone

from .models import Event, EventResult, Registration, Feedback


class EventForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        minimum = timezone.localtime(timezone.now()).replace(second=0, microsecond=0)
        self.fields["date"].widget.attrs.update({
            "min": minimum.strftime("%Y-%m-%dT%H:%M"),
            "step": "60",
        })

    def clean_date(self):
        event_date = self.cleaned_data["date"]
        if event_date < timezone.now():
            raise forms.ValidationError("Дата мероприятия не может быть в прошлом.")
        return event_date

    class Meta:
        model = Event
        fields = ("title", "event_type", "description", "date", "location")
        widgets = {
            "date": forms.DateTimeInput(
                attrs={"type": "datetime-local"},
                format="%Y-%m-%dT%H:%M",
            ),
        }

class EventRegistrationForm(forms.ModelForm):
    class Meta:
        model = Registration
        fields = ()

class EventResultForm(forms.ModelForm):
    class Meta:
        model = EventResult
        fields = ("finish_time", "place", "score")
        widgets = {
            "finish_time": forms.TextInput(attrs={"placeholder": "01:25:30"}),
        }

class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ("author_name", "email", "message")