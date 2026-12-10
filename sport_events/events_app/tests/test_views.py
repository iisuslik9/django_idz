from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts_app.models import User
from events_app.models import Event, Organizer, Participant, Registration


class EventViewTestCase(TestCase):
    def setUp(self):
        self.organizer_profile = Organizer.objects.create(full_name="Спортивный клуб")
        self.organizer_user = User.objects.create_user(
            username="organizer1",
            password="TestPassword123!",
            role=User.Role.ORGANIZER,
            organizer=self.organizer_profile,
        )
        self.participant_profile = Participant.objects.create(full_name="Иван Иванов")
        self.participant_user = User.objects.create_user(
            username="participant1",
            email="participant@example.com",
            password="TestPassword123!",
            role=User.Role.PARTICIPANT,
            participant=self.participant_profile,
        )
        self.event = Event.objects.create(
            organizer=self.organizer_profile,
            title="Городской забег",
            event_type=Event.EventType.MARATHON,
            description="Забег на 10 км",
            date=timezone.now() + timedelta(days=7),
            location="Москва",
        )


class RegisterForEventViewTests(EventViewTestCase):
    @patch("events_app.views.send_email_task.delay")
    # Регистрация участника создает запись и ставит письмо в очередь.
    def test_participant_registration_creates_record_and_queues_email(self, send_email):
        self.client.force_login(self.participant_user)

        response = self.client.post(
            reverse("register_for_event", args=[self.event.pk]),
        )

        registration = Registration.objects.get(
            participant=self.participant_profile,
            event=self.event,
        )
        self.assertRedirects(response, reverse("participant_cabinet"))
        self.assertEqual(registration.status, Registration.Status.CONFIRMED)
        send_email.assert_called_once()
        self.assertEqual(
            send_email.call_args.kwargs["recipient_list"],
            [self.participant_user.email],
        )
        self.assertEqual(
            send_email.call_args.kwargs["subject"],
            f"Подтверждение регистрации: {self.event.title}",
        )
        self.assertIn(self.event.title, send_email.call_args.kwargs["message"])

    # Без email участника регистрация проходит, но письмо не ставится в очередь.
    def test_registration_without_email_does_not_queue_notification(self):
        self.participant_user.email = ""
        self.participant_user.save(update_fields=["email"])
        self.client.force_login(self.participant_user)

        with patch("events_app.views.send_email_task.delay") as send_email:
            response = self.client.post(
                reverse("register_for_event", args=[self.event.pk]),
            )

        self.assertRedirects(response, reverse("participant_cabinet"))
        self.assertTrue(
            Registration.objects.filter(
                participant=self.participant_profile,
                event=self.event,
            ).exists()
        )
        send_email.assert_not_called()

    # Повторная регистрация восстанавливает отмененное участие.
    def test_cancelled_registration_is_confirmed_again(self):
        registration = Registration.objects.create(
            participant=self.participant_profile,
            event=self.event,
            status=Registration.Status.CANCELLED,
        )
        self.client.force_login(self.participant_user)

        with patch("events_app.views.send_email_task.delay"):
            response = self.client.post(
                reverse("register_for_event", args=[self.event.pk]),
            )

        registration.refresh_from_db()
        self.assertRedirects(response, reverse("participant_cabinet"))
        self.assertEqual(registration.status, Registration.Status.CONFIRMED)
        self.assertEqual(
            Registration.objects.filter(
                participant=self.participant_profile,
                event=self.event,
            ).count(),
            1,
        )

    # Организатор не может записаться на мероприятие как участник.
    def test_organizer_cannot_register_for_event(self):
        self.client.force_login(self.organizer_user)

        response = self.client.post(
            reverse("register_for_event", args=[self.event.pk]),
        )

        self.assertRedirects(response, reverse("event_detail", args=[self.event.pk]))
        self.assertFalse(Registration.objects.filter(event=self.event).exists())

    # Участник не может зарегистрироваться на прошедшее мероприятие.
    def test_participant_cannot_register_for_past_event(self):
        past_event = Event.objects.create(
            organizer=self.organizer_profile,
            title="Прошедший забег",
            event_type=Event.EventType.MARATHON,
            description="Забег уже состоялся",
            date=timezone.now() - timedelta(days=1),
            location="Москва",
        )
        self.client.force_login(self.participant_user)

        with patch("events_app.views.send_email_task.delay") as send_email:
            response = self.client.post(
                reverse("register_for_event", args=[past_event.pk]),
            )

        self.assertRedirects(response, reverse("event_detail", args=[past_event.pk]))
        self.assertFalse(
            Registration.objects.filter(
                participant=self.participant_profile,
                event=past_event,
            ).exists()
        )
        send_email.assert_not_called()


class CancelRegistrationViewTests(EventViewTestCase):
    def setUp(self):
        super().setUp()
        self.registration = Registration.objects.create(
            participant=self.participant_profile,
            event=self.event,
        )

    # Участник может отменить собственную регистрацию.
    def test_participant_can_cancel_own_registration(self):
        self.client.force_login(self.participant_user)

        response = self.client.post(
            reverse("cancel_registration", args=[self.registration.pk]),
        )

        self.registration.refresh_from_db()
        self.assertRedirects(response, reverse("participant_cabinet"))
        self.assertEqual(self.registration.status, Registration.Status.CANCELLED)

    # Участник не может отменить чужую регистрацию.
    def test_participant_cannot_cancel_another_participants_registration(self):
        other_profile = Participant.objects.create(full_name="Петр Петров")
        other_user = User.objects.create_user(
            username="participant2",
            password="TestPassword123!",
            role=User.Role.PARTICIPANT,
            participant=other_profile,
        )
        self.client.force_login(other_user)

        response = self.client.post(
            reverse("cancel_registration", args=[self.registration.pk]),
        )

        self.registration.refresh_from_db()
        self.assertRedirects(response, reverse("participant_cabinet"))
        self.assertEqual(self.registration.status, Registration.Status.CONFIRMED)


class CreateEventViewTests(EventViewTestCase):
    # Организатор может создать мероприятие от своего имени.
    def test_organizer_can_create_event(self):
        self.client.force_login(self.organizer_user)

        response = self.client.post(
            reverse("create_event"),
            {
                "title": "Новый турнир",
                "event_type": "tournament",
                "description": "Открытый турнир",
                "date": timezone.localtime(timezone.now() + timedelta(days=14)).strftime("%Y-%m-%dT%H:%M"),
                "location": "Казань",
            },
        )

        created_event = Event.objects.get(title="Новый турнир")
        self.assertRedirects(response, reverse("organizer_cabinet"))
        self.assertEqual(created_event.organizer, self.organizer_profile)

    # Участник не может создавать мероприятия.
    def test_participant_cannot_create_event(self):
        self.client.force_login(self.participant_user)

        response = self.client.post(reverse("create_event"), {})

        self.assertRedirects(response, reverse("home"))
        self.assertFalse(Event.objects.filter(title="Новый турнир").exists())


class PublishResultViewTests(EventViewTestCase):
    def setUp(self):
        super().setUp()
        self.registration = Registration.objects.create(
            participant=self.participant_profile,
            event=self.event,
        )

    # Организатор публикует результат и ставит уведомление участнику в очередь.
    @patch("events_app.views.send_email_task.delay")
    def test_organizer_publishes_result_and_queues_notification(self, send_email):
        self.client.force_login(self.organizer_user)

        response = self.client.post(
            reverse("add_or_edit_result", args=[self.registration.pk]),
            {"finish_time": "01:25:30", "place": "1", "score": "10.50"},
        )

        result = self.registration.result
        self.assertRedirects(response, reverse("manage_event", args=[self.event.pk]))
        self.assertEqual(result.place, 1)
        self.assertEqual(str(result.score), "10.50")
        send_email.assert_called_once()
        self.assertEqual(
            send_email.call_args.kwargs["recipient_list"],
            [self.participant_user.email],
        )
        self.assertEqual(
            send_email.call_args.kwargs["subject"],
            f"Результаты мероприятия: {self.event.title}",
        )
        self.assertIn("Место: 1", send_email.call_args.kwargs["message"])
        self.assertIn("Баллы: 10.50", send_email.call_args.kwargs["message"])

    # Организатор может отредактировать уже опубликованный результат.
    @patch("events_app.views.send_email_task.delay")
    def test_organizer_can_edit_existing_result(self, send_email):
        from events_app.models import EventResult

        EventResult.objects.create(
            registration=self.registration,
            place=2,
            score="8.00",
        )
        self.client.force_login(self.organizer_user)

        response = self.client.post(
            reverse("add_or_edit_result", args=[self.registration.pk]),
            {"finish_time": "01:20:00", "place": "1", "score": "10.00"},
        )

        self.registration.result.refresh_from_db()
        self.assertRedirects(response, reverse("manage_event", args=[self.event.pk]))
        self.assertEqual(self.registration.result.place, 1)
        self.assertEqual(
            EventResult.objects.filter(registration=self.registration).count(),
            1,
        )
        send_email.assert_called_once()

    # Участник не может публиковать результаты.
    def test_participant_cannot_publish_result(self):
        self.client.force_login(self.participant_user)

        with patch("events_app.views.send_email_task.delay") as send_email:
            response = self.client.post(
                reverse("add_or_edit_result", args=[self.registration.pk]),
                {"finish_time": "01:25:30", "place": "1", "score": "10.50"},
            )

        self.assertRedirects(response, reverse("home"))
        self.assertFalse(hasattr(self.registration, "result"))
        send_email.assert_not_called()

    # Организатор другого мероприятия не может публиковать этот результат.
    def test_other_organizer_cannot_publish_result(self):
        other_organizer = Organizer.objects.create(full_name="Другой клуб")
        other_user = User.objects.create_user(
            username="organizer2",
            password="TestPassword123!",
            role=User.Role.ORGANIZER,
            organizer=other_organizer,
        )
        self.client.force_login(other_user)

        with patch("events_app.views.send_email_task.delay") as send_email:
            response = self.client.post(
                reverse("add_or_edit_result", args=[self.registration.pk]),
                {"finish_time": "01:25:30", "place": "1", "score": "10.50"},
            )

        self.assertEqual(response.status_code, 404)
        self.assertFalse(hasattr(self.registration, "result"))
        send_email.assert_not_called()

    # Без email участника результат сохраняется, но уведомление не отправляется.
    @patch("events_app.views.send_email_task.delay")
    def test_result_without_participant_email_does_not_queue_notification(self, send_email):
        self.participant_user.email = ""
        self.participant_user.save(update_fields=["email"])
        self.client.force_login(self.organizer_user)

        response = self.client.post(
            reverse("add_or_edit_result", args=[self.registration.pk]),
            {"finish_time": "01:25:30", "place": "1", "score": "10.50"},
        )

        self.assertRedirects(response, reverse("manage_event", args=[self.event.pk]))
        self.assertTrue(hasattr(self.registration, "result"))
        send_email.assert_not_called()
