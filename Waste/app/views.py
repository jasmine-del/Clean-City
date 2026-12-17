from django.contrib import messages
from django.contrib.auth import login, logout, get_user_model, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.http import urlsafe_base64_decode
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.decorators.cache import never_cache

from .forms import (
    RegisterForm, LoginForm, CustomPasswordResetForm, CustomSetPasswordForm,
    ProfileForm, CustomPasswordChangeForm, ReportForm,
)
from .models import Report, Notification, CommunityEvent

User = get_user_model()


def home_view(request):
    return render(request, "home.html")


def register_view(request):
    if request.user.is_authenticated:
        return redirect("home")

    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("home")
    return render(request, "accounts/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("home")

    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        return redirect("home")
    return render(request, "accounts/login.html", {"form": form})


@require_POST
def logout_view(request):
    logout(request)
    return redirect("login")


@login_required
def profile_view(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    saved = False
    if request.method == "POST" and form.is_valid():
        form.save()
        saved = True
    return render(request, "accounts/profile.html", {"form": form, "profile_saved": saved})


@login_required
def change_password_view(request):
    form = CustomPasswordChangeForm(request.user, request.POST or None)
    saved = False
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        saved = True
        form = CustomPasswordChangeForm(user)
    return render(request, "accounts/change_password.html", {"form": form, "password_saved": saved})


def password_reset_view(request):
    form = CustomPasswordResetForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save(
            request=request,
            use_https=request.is_secure(),
            email_template_name="accounts/password_reset_email.html",
            subject_template_name="accounts/password_reset_subject.txt",
        )
        return redirect("password_reset_done")
    return render(request, "accounts/password_reset_form.html", {"form": form})


def password_reset_done_view(request):
    return render(request, "accounts/password_reset_done.html")


def password_reset_confirm_view(request, uidb64, token):
    try:
        user = User.objects.get(pk=urlsafe_base64_decode(uidb64).decode())
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is None or not default_token_generator.check_token(user, token):
        return render(request, "accounts/password_reset_confirm.html", {"validlink": False})

    form = CustomSetPasswordForm(user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("password_reset_complete")
    return render(request, "accounts/password_reset_confirm.html", {"form": form, "validlink": True})


def password_reset_complete_view(request):
    return render(request, "accounts/password_reset_complete.html")


@login_required
def report_create_view(request):
    form = ReportForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        report = form.save(commit=False)
        report.user = request.user
        report.save()
        return redirect("report_detail", pk=report.pk)
    return render(request, "reports/report_form.html", {"form": form})


@login_required
def report_list_view(request):
    reports = Report.objects.filter(user=request.user).select_related("category")
    return render(request, "reports/report_list.html", {"reports": reports})


@login_required
def report_detail_view(request, pk):
    report = get_object_or_404(Report, pk=pk, user=request.user)
    return render(request, "reports/report_detail.html", {"report": report})


@login_required
def notification_list_view(request):
    notifications = request.user.notifications.select_related("report")
    return render(request, "notifications/notification_list.html", {"notifications": notifications})


@login_required
def notification_open_view(request, pk):
    notification = get_object_or_404(Notification, pk=pk, user=request.user)
    notification.is_read = True
    notification.save(update_fields=["is_read"])
    return redirect("report_detail", pk=notification.report.pk)


@never_cache
def community_events_view(request):

    today = timezone.localdate()

    upcoming_events = CommunityEvent.objects.filter(
        event_date__gte=today
    ).order_by("event_date")

    completed_events = CommunityEvent.objects.filter(
        event_date__lt=today
    ).order_by("-event_date")

    context = {
        "upcoming_events": upcoming_events,
        "completed_events": completed_events,
    }

    return render(
        request,
        "community_events.html",
        context
    )


@never_cache
def community_event_join_view(request, event_id):

    event = get_object_or_404(
        CommunityEvent,
        pk=event_id
    )

    if not event.can_join:

        messages.error(
            request,
            "This event has already been completed."
        )

        return redirect("community_events")

    return redirect(event.google_form_link)    