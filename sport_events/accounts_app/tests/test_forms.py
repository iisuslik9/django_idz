from django.contrib.auth.models import Group
from django.test import TestCase

from accounts_app.forms import OrganizerRegistrationForm, ParticipantRegistrationForm
from accounts_app.models import User


class ParticipantRegistrationFormTests(TestCase):
    def setUp(self):
        self.organizer_group = Group.objects.create(name="organizer")
        self.form_data = {
            "username": "participant1",
            "email": "participant@example.com",
            "full_name": "Иван Иванов",
            "birth_date": "2000-01-15",
            "city": "Москва",
            "password1": "TestPassword123!",
            "password2": "TestPassword123!",
        }

    # Проверяет создание подтвержденного участника без доступа организатора.
    def test_registration_creates_approved_participant(self):
        form = ParticipantRegistrationForm(data=self.form_data)
        self.assertTrue(form.is_valid(), form.errors)

        user = form.save()

        self.assertEqual(user.role, User.Role.PARTICIPANT)
        self.assertTrue(user.is_approved)
        self.assertEqual(user.participant.full_name, "Иван Иванов")
        self.assertEqual(user.participant.city, "Москва")
        self.assertFalse(user.groups.filter(pk=self.organizer_group.pk).exists())
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    # Проверяет отказ регистрации при несовпадающих паролях.
    def test_registration_rejects_mismatched_passwords(self):
        self.form_data["password2"] = "DifferentPassword123!"
        form = ParticipantRegistrationForm(data=self.form_data)

        self.assertFalse(form.is_valid())
        self.assertIn("password2", form.errors)


class OrganizerRegistrationFormTests(TestCase):
    def setUp(self):
        self.organizer_group = Group.objects.create(name="organizer")
        self.form_data = {
            "username": "organizer1",
            "email": "organizer@example.com",
            "full_name": "Спортивный клуб",
            "phone": "+70000000000",
            "password1": "TestPassword123!",
            "password2": "TestPassword123!",
        }

    # Проверяет создание организатора на подтверждение без staff-доступа.
    def test_registration_creates_unapproved_organizer_without_staff_access(self):
        form = OrganizerRegistrationForm(data=self.form_data)
        self.assertTrue(form.is_valid(), form.errors)

        user = form.save()

        self.assertEqual(user.role, User.Role.ORGANIZER)
        self.assertFalse(user.is_approved)
        self.assertEqual(user.organizer.full_name, "Спортивный клуб")
        self.assertFalse(user.groups.filter(pk=self.organizer_group.pk).exists())
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
