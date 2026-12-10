from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import render, redirect

from events_app.jwt_utils import create_tokens

from .forms import (
    ParticipantRegistrationForm,
    OrganizerRegistrationForm,
    ParticipantProfileEditForm,
    OrganizerProfileEditForm,
)
from .models import User


def register_participant(request):
    if request.method == "POST":
        form = ParticipantRegistrationForm(request.POST)

        if form.is_valid():
            user = form.save()
            access_token, refresh_token = create_tokens(user)
            response = redirect("home")
            response.set_cookie(
                "access_token",
                access_token,
                max_age=60,
                httponly=True,
                samesite="Lax",
            )
            response.set_cookie(
                "refresh_token",
                refresh_token,
                max_age=7 * 24 * 60 * 60,
                httponly=True,
                samesite="Lax",
            )
            return response
    else:
        form = ParticipantRegistrationForm()

    return render(
        request,
        "accounts_app/register_participant.html",
        {"form": form},
    )


def register_organizer(request):
    if request.method == "POST":
        form = OrganizerRegistrationForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("organizer_pending")
    else:
        form = OrganizerRegistrationForm()

    return render(
        request,
        "accounts_app/register_organizer.html",
        {"form": form},
    )


def organizer_pending(request):
    return render(
        request,
        "accounts_app/organizer_pending.html",
    )


class UserLoginView(LoginView):
    template_name = "accounts_app/login.html"
    redirect_authenticated_user = True

    def form_valid(self, form):
        user = form.get_user()

        if user.role == User.Role.ORGANIZER and not user.is_approved:
            request = self.request
            if hasattr(request, "session"):
                request.session.flush()
            return redirect("organizer_pending")

        access_token, refresh_token = create_tokens(user)
        response = redirect("profile")
        response.set_cookie(
            "access_token",
            access_token,
            max_age=60,
            httponly=True,
            samesite="Lax",
        )
        response.set_cookie(
            "refresh_token",
            refresh_token,
            max_age=7 * 24 * 60 * 60,
            httponly=True,
            samesite="Lax",
        )
        return response


class UserLogoutView(LogoutView):
    next_page = "login"

    def dispatch(self, request, *args, **kwargs):
        if hasattr(request, "session"):
            request.session.flush()

        response = redirect(self.next_page)
        response.delete_cookie("access_token")
        response.delete_cookie("refresh_token")
        return response


@login_required
def profile(request):
    return render(
        request,
        "accounts_app/profile.html",
        {"profile": request.user},
    )


@login_required
def edit_profile(request):
    # Выбираем класс формы в зависимости от роли пользователя
    if request.user.role == User.Role.ORGANIZER:
        form_class = OrganizerProfileEditForm
    else:
        form_class = ParticipantProfileEditForm

    if request.method == "POST":
        form = form_class(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect("profile")
    else:
        form = form_class(instance=request.user)

    return render(request, "accounts_app/edit_profile.html", {"form": form})