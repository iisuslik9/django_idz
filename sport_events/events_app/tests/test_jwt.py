from datetime import timedelta

from django.test import TestCase

from accounts_app.models import User
from events_app.jwt_utils import create_tokens, decode_token


class JWTUtilsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="jwt_user",
            password="TestPassword123!",
            role=User.Role.PARTICIPANT,
        )

    def test_create_and_decode_access_and_refresh_tokens(self):
        access_token, refresh_token = create_tokens(self.user)

        self.assertEqual(decode_token(access_token, "access"), self.user)
        self.assertEqual(decode_token(refresh_token, "refresh"), self.user)

    def test_token_type_must_match_expected_type(self):
        access_token, refresh_token = create_tokens(self.user)

        self.assertIsNone(decode_token(access_token, "refresh"))
        self.assertIsNone(decode_token(refresh_token, "access"))

    def test_expired_access_token_returns_none(self):
        import jwt
        from django.conf import settings
        from datetime import datetime, timezone

        expired = jwt.encode(
            {
                "user_id": self.user.pk,
                "iat": datetime.now(timezone.utc) - timedelta(minutes=2),
                "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
                "type": "access",
            },
            settings.SECRET_KEY,
            algorithm="HS256",
        )

        self.assertIsNone(decode_token(expired, "access"))
