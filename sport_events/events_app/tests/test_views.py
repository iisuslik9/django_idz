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
        self.assertEqual(send_email.call_args.kwargs["recipient_list"], [self.participant_user.email])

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
