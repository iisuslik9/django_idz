from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from events_app.forms import EventForm, EventRegistrationForm, EventResultForm, FeedbackForm


class EventFormTests(TestCase):
    # Проверяет валидные данные мероприятия.
    def test_valid_event_form(self):
        future_date = timezone.localtime(timezone.now() + timedelta(days=7)).strftime("%Y-%m-%dT%H:%M")
        form = EventForm(
            data={
                "title": "Городской забег",
                "event_type": "marathon",
                "description": "Забег на 10 км",
                "date": future_date,
                "location": "Москва",
            }
        )

        self.assertTrue(form.is_valid(), form.errors)

    # Не позволяет создать мероприятие на прошедшую дату.
    def test_event_cannot_be_in_the_past(self):
        past_date = timezone.localtime(timezone.now() - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        form = EventForm(
            data={
                "title": "Прошедший забег",
                "event_type": "marathon",
                "description": "Забег уже состоялся",
                "date": past_date,
                "location": "Москва",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("date", form.errors)

    # Проверяет обязательность названия мероприятия.
    def test_event_title_is_required(self):
        future_date = timezone.localtime(timezone.now() + timedelta(days=7)).strftime("%Y-%m-%dT%H:%M")
        form = EventForm(
            data={
                "event_type": "marathon",
                "description": "Забег на 10 км",
                "date": future_date,
                "location": "Москва",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("title", form.errors)


class EventRegistrationFormTests(TestCase):
    # Проверяет, что форма регистрации не принимает поля пользователя.
    def test_registration_form_has_no_user_editable_fields(self):
        form = EventRegistrationForm(data={})

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(list(form.fields), [])


class EventResultFormTests(TestCase):
    # Проверяет корректные данные результата.
    def test_valid_result_form(self):
        form = EventResultForm(
            data={
                "finish_time": "01:25:30",
                "place": "1",
                "score": "10.50",
            }
        )

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["place"], 1)


class FeedbackFormTests(TestCase):
    # Проверяет корректные данные отзыва.
    def test_valid_feedback_form(self):
        form = FeedbackForm(
            data={
                "author_name": "Мария",
                "email": "maria@example.com",
                "message": "Отличное мероприятие",
            }
        )

        self.assertTrue(form.is_valid(), form.errors)

    # Проверяет формат email в отзыве.
    def test_feedback_requires_valid_email(self):
        form = FeedbackForm(
            data={
                "author_name": "Мария",
                "email": "not-an-email",
                "message": "Отличное мероприятие",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)
