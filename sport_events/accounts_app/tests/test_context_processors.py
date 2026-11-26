from django.contrib.auth.models import AnonymousUser, Group
from django.test import RequestFactory, TestCase

from accounts_app.models import User
from events_app.context_processors import is_organizer


class IsOrganizerContextProcessorTests(TestCase):
    def setUp(self):
        self.request = RequestFactory().get("/")
        self.organizer_group = Group.objects.create(name="organizer")

    # Анонимный пользователь не определяется как организатор.
    def test_anonymous_user_is_not_an_organizer(self):
        self.request.user = AnonymousUser()

        self.assertFalse(is_organizer(self.request)["is_organizer"])

    # Для распознавания организатора нужны роль и группа.
    def test_organizer_role_and_group_are_required(self):
        organizer = User.objects.create_user(
            username="organizer1",
            password="TestPassword123!",
            role=User.Role.ORGANIZER,
        )
        organizer.groups.add(self.organizer_group)
        self.request.user = organizer

        self.assertTrue(is_organizer(self.request)["is_organizer"])

    # Участник не становится организатором из-за членства в группе.
    def test_participant_is_not_organizer_even_if_in_group(self):
        participant = User.objects.create_user(
            username="participant1",
            password="TestPassword123!",
            role=User.Role.PARTICIPANT,
        )
        participant.groups.add(self.organizer_group)
        self.request.user = participant

        self.assertFalse(is_organizer(self.request)["is_organizer"])

    # Организатор без нужной группы не распознается.
    def test_organizer_without_group_is_not_recognized(self):
        organizer = User.objects.create_user(
            username="organizer1",
            password="TestPassword123!",
            role=User.Role.ORGANIZER,
        )
        self.request.user = organizer

        self.assertFalse(is_organizer(self.request)["is_organizer"])
