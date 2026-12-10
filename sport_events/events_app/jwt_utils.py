from datetime import datetime, timedelta, timezone

import jwt
from django.conf import settings
from django.contrib.auth import get_user_model


ACCESS_TOKEN_LIFETIME = timedelta(minutes=1)
REFRESH_TOKEN_LIFETIME = timedelta(days=7)


def create_tokens(user):
    now = datetime.now(timezone.utc)

    access_payload = {
        "user_id": user.pk,
        "iat": now,
        "exp": now + ACCESS_TOKEN_LIFETIME,
        "type": "access",
    }
    refresh_payload = {
        "user_id": user.pk,
        "iat": now,
        "exp": now + REFRESH_TOKEN_LIFETIME,
        "type": "refresh",
    }

    access_token = jwt.encode(access_payload, settings.SECRET_KEY, algorithm="HS256")
    refresh_token = jwt.encode(refresh_payload, settings.SECRET_KEY, algorithm="HS256")
    return access_token, refresh_token


def decode_token(token, expected_type):
    if not token:
        return None

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        if payload.get("type") != expected_type:
            return None

        user_id = payload.get("user_id")
        if user_id is None:
            return None

        return get_user_model().objects.filter(pk=user_id).first()
    except (jwt.InvalidTokenError, jwt.PyJWTError):
        return None
