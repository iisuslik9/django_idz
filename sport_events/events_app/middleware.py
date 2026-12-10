from django.contrib.auth.models import AnonymousUser

from .jwt_utils import create_tokens, decode_token


class JWTAuthMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        access_token = request.COOKIES.get("access_token")
        refresh_token = request.COOKIES.get("refresh_token")

        user = decode_token(access_token, "access")
        new_access_token = None

        if user is None:
            refresh_user = decode_token(refresh_token, "refresh")
            if refresh_user is not None:
                new_access_token, _ = create_tokens(refresh_user)
                user = refresh_user

        if user is not None:
            request.user = user
        else:
            session_user = getattr(request, "user", None)
            if session_user is not None and getattr(session_user, "is_authenticated", False):
                request.user = session_user
            else:
                request.user = AnonymousUser()

        response = self.get_response(request)

        if new_access_token:
            response.set_cookie(
                "access_token",
                new_access_token,
                max_age=60,
                httponly=True,
                samesite="Lax",
            )

        return response
