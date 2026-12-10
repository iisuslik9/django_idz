from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from events_app.tasks import send_email_task


class SendEmailTaskTests(SimpleTestCase):
    @override_settings(DEFAULT_FROM_EMAIL="noreply@example.com")
    @patch("events_app.tasks.send_mail")
    def test_send_email_task_calls_send_mail(self, send_mail):
        send_mail.return_value = 1

        result = send_email_task.run(
            subject="Тестовое уведомление",
            message="Текст уведомления",
            recipient_list=["participant@example.com"],
        )

        self.assertEqual(result, 1)
        send_mail.assert_called_once_with(
            subject="Тестовое уведомление",
            message="Текст уведомления",
            from_email="noreply@example.com",
            recipient_list=["participant@example.com"],
            fail_silently=False,
        )
