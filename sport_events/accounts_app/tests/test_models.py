from django.test import TestCase

from accounts_app.models import User
from events_app.models import Organizer, Participant


class UserModelTests(TestCase):
    # Проверяет значения пользователя по умолчанию.
    def test_new_user_defaults_to_participant_and_unapproved(self):
        user = User.objects.create_user(
            username="participant_user",
            password="TestPassword123!",
        )

        self.assertEqual(user.role, User.Role.PARTICIPANT)
        self.assertFalse(user.is_approved)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    # Проверяет подпись роли организатора.
    def test_role_display_for_organizer(self):
        user = User(
            username="organizer_user",
            role=User.Role.ORGANIZER,
        )

        self.assertEqual(user.get_role_display(), "Организатор")

    # Проверяет строковое представление пользователя.
    def test_string_representation_uses_username_and_role(self):
        user = User.objects.create_user(
            username="participant_user",
            password="TestPassword123!",
            role=User.Role.PARTICIPANT,
        )

        self.assertEqual(str(user), "participant_user — Участник")

    # Проверяет связь пользователя с карточкой участника.
    def test_user_can_be_linked_to_participant_card(self):
        participant = Participant.objects.create(full_name="Иван Иванов")
        user = User.objects.create_user(
            username="participant_user",
            password="TestPassword123!",
            role=User.Role.PARTICIPANT,
            participant=participant,
        )

        self.assertEqual(user.participant, participant)
        self.assertEqual(participant.user_account, user)

    # Проверяет связь пользователя с карточкой организатора.
    def test_user_can_be_linked_to_organizer_card(self):
        organizer = Organizer.objects.create(full_name="Спортивный клуб")
        user = User.objects.create_user(
            username="organizer_user",
            password="TestPassword123!",
            role=User.Role.ORGANIZER,
            organizer=organizer,
        )

        self.assertEqual(user.organizer, organizer)
        self.assertEqual(organizer.user_account, user)
