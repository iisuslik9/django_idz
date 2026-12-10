from django.test import TestCase
from django.urls import reverse

from accounts_app.models import User
from events_app.models import Participant


class AccountRegistrationViewTests(TestCase):
    # Успешная регистрация участника сразу выполняет вход.
    def test_participant_registration_logs_user_in(self):
        response = self.client.post(
            reverse("register_participant"),
            {
                "username": "participant1",
                "email": "participant@example.com",
                "full_name": "Иван Иванов",
                "birth_date": "2000-01-15",
                "city": "Москва",
                "password1": "TestPassword123!",
                "password2": "TestPassword123!",
            },
        )

        user = User.objects.get(username="participant1")
        self.assertRedirects(response, reverse("home"))
        self.assertIn("access_token", self.client.cookies)
        self.assertIn("refresh_token", self.client.cookies)
        self.assertTrue(self.client.cookies["access_token"]["httponly"])
        self.assertTrue(self.client.cookies["refresh_token"]["httponly"])
        self.assertEqual(user.role, User.Role.PARTICIPANT)

    # Регистрация организатора переводит на страницу ожидания.
    def test_organizer_registration_redirects_to_pending_page(self):
        response = self.client.post(
            reverse("register_organizer"),
            {
                "username": "organizer1",
                "email": "organizer@example.com",
                "full_name": "Спортивный клуб",
                "phone": "+70000000000",
                "password1": "TestPassword123!",
                "password2": "TestPassword123!",
            },
        )

        user = User.objects.get(username="organizer1")
        self.assertRedirects(response, reverse("organizer_pending"))
        self.assertEqual(user.role, User.Role.ORGANIZER)
        self.assertFalse(user.is_approved)


class AccountAuthenticationViewTests(TestCase):
    # Неподтвержденный организатор не остается авторизованным.
    def test_unapproved_organizer_is_logged_out_after_login_attempt(self):
        user = User.objects.create_user(
            username="organizer1",
            email="organizer@example.com",
            password="TestPassword123!",
            role=User.Role.ORGANIZER,
            is_approved=False,
        )

        response = self.client.post(
            reverse("login"),
            {"username": user.username, "password": "TestPassword123!"},
        )

        self.assertRedirects(response, reverse("organizer_pending"))
        self.assertNotIn("_auth_user_id", self.client.session)

    # Страница профиля требует авторизации.
    def test_profile_requires_login(self):
        response = self.client.get(reverse("profile"))

        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('profile')}",
        )

    # Успешный вход выдает access и refresh токены в HttpOnly-куках.
    def test_successful_login_sets_jwt_cookies(self):
        user = User.objects.create_user(
            username="participant1",
            email="participant@example.com",
            password="TestPassword123!",
            role=User.Role.PARTICIPANT,
            is_approved=True,
        )

        response = self.client.post(
            reverse("login"),
            {"username": user.username, "password": "TestPassword123!"},
        )

        self.assertRedirects(response, reverse("profile"))
        self.assertIn("access_token", self.client.cookies)
        self.assertIn("refresh_token", self.client.cookies)
        self.assertTrue(self.client.cookies["access_token"]["httponly"])
        self.assertTrue(self.client.cookies["refresh_token"]["httponly"])


class ProfileEditViewTests(TestCase):
    # Изменение профиля обновляет пользователя и карточку участника.
    def test_participant_can_update_profile_and_participant_card(self):
        participant = Participant.objects.create(full_name="Старое имя")
        user = User.objects.create_user(
            username="participant1",
            email="old@example.com",
            password="TestPassword123!",
            role=User.Role.PARTICIPANT,
            participant=participant,
        )
        self.client.force_login(user)

        response = self.client.post(
            reverse("edit_profile"),
            {
                "username": "participant1",
                "email": "new@example.com",
                "full_name": "Новое имя",
                "birth_date": "2000-01-15",
                "city": "Казань",
            },
        )

        user.refresh_from_db()
        participant.refresh_from_db()
        self.assertRedirects(response, reverse("profile"))
        self.assertEqual(user.email, "new@example.com")
        self.assertEqual(participant.full_name, "Новое имя")
        self.assertEqual(participant.city, "Казань")
