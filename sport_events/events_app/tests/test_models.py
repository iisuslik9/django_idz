from datetime import datetime, timezone as datetime_timezone

from django.db import IntegrityError, transaction
from django.test import TestCase

from events_app.models import (
    Event,
    EventResult,
    Feedback,
    Organizer,
    Participant,
    Registration,
)


class EventModelTests(TestCase):
    def setUp(self):
        self.organizer = Organizer.objects.create(full_name="Спортивный клуб")
        self.event = Event.objects.create(
            organizer=self.organizer,
            title="Городской забег",
            event_type=Event.EventType.MARATHON,
            description="Забег на 10 км",
            date=datetime(2026, 12, 1, 10, 0, tzinfo=datetime_timezone.utc),
            location="Москва",
        )

    # Проверяет строковое представление мероприятия.
    def test_event_string_contains_title_and_date(self):
        self.assertEqual(str(self.event), "Городской забег (01.12.2026)")

    # Проверяет сортировку мероприятий по дате.
    def test_events_are_ordered_by_date(self):
        later_event = Event.objects.create(
            organizer=self.organizer,
            title="Поздний забег",
            description="Позднее мероприятие",
            date=datetime(2026, 12, 2, 10, 0, tzinfo=datetime_timezone.utc),
            location="Казань",
        )

        self.assertEqual(list(Event.objects.all()), [self.event, later_event])


class RegistrationModelTests(TestCase):
    def setUp(self):
        organizer = Organizer.objects.create(full_name="Спортивный клуб")
        self.participant = Participant.objects.create(full_name="Иван Иванов")
        self.event = Event.objects.create(
            organizer=organizer,
            title="Городской забег",
            description="Забег на 10 км",
            date=datetime(2026, 12, 1, 10, 0, tzinfo=datetime_timezone.utc),
            location="Москва",
        )
        self.registration = Registration.objects.create(
            participant=self.participant,
            event=self.event,
        )

    # Новая регистрация создается подтвержденной.
    def test_registration_defaults_to_confirmed(self):
        self.assertEqual(self.registration.status, Registration.Status.CONFIRMED)

    # Проверяет строковое представление регистрации.
    def test_registration_string_contains_participant_and_event(self):
        self.assertEqual(
            str(self.registration),
            "Иван Иванов — Городской забег (Подтверждено)",
        )

    # Один участник не может зарегистрироваться на событие повторно.
    def test_participant_cannot_register_for_same_event_twice(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Registration.objects.create(
                    participant=self.participant,
                    event=self.event,
                )


class EventRelatedModelTests(TestCase):
    def setUp(self):
        organizer = Organizer.objects.create(full_name="Спортивный клуб")
        participant = Participant.objects.create(full_name="Иван Иванов")
        event = Event.objects.create(
            organizer=organizer,
            title="Городской забег",
            description="Забег на 10 км",
            date=datetime(2026, 12, 1, 10, 0, tzinfo=datetime_timezone.utc),
            location="Москва",
        )
        registration = Registration.objects.create(
            participant=participant,
            event=event,
        )
        self.result = EventResult.objects.create(
            registration=registration,
            place=1,
            score="10.00",
        )
        self.feedback = Feedback.objects.create(
            event=event,
            author_name="Мария",
            email="maria@example.com",
            message="Отличная организация",
        )

    # Проверяет строковое представление результата.
    def test_result_string_identifies_participant_and_event(self):
        self.assertEqual(
            str(self.result),
            "Результат: Иван Иванов (Городской забег)",
        )

    # Проверяет строковое представление отзыва.
    def test_feedback_string_identifies_author_and_event(self):
        self.assertEqual(
            str(self.feedback),
            "Отзыв от Мария на «Городской забег»",
        )
