import secrets
import math
import smtplib

from datetime import timedelta
from pathlib import Path
from django.utils import timezone
from .models import CommunityEvent
from django.conf import settings

from django.contrib import messages

from django.contrib.auth import (
    login,
    logout,
    get_user_model,
    update_session_auth_hash
)

from django.contrib.auth.decorators import login_required

from django.contrib.auth.tokens import default_token_generator

from django.core.mail import send_mail

from django.db import transaction, IntegrityError

from django.http import FileResponse, Http404

from django.shortcuts import (
    render,
    redirect,
    get_object_or_404
)

from django.utils import timezone

from django.utils.http import urlsafe_base64_decode

from django.utils.crypto import (
    salted_hmac,
    constant_time_compare
)

from django.views.decorators.http import require_POST

from django.views.decorators.cache import never_cache

from .forms import (
    RegisterForm,
    LoginForm,
    CustomPasswordResetForm,
    CustomSetPasswordForm,
    ProfileForm,
    CustomPasswordChangeForm,
    ReportForm,
)

from .models import (
    Report,
    Notification,
    CommunityEvent,
    PendingRegistration
)


User = get_user_model()


# OTP settings
OTP_LIFETIME = timedelta(minutes=2)

PENDING_RETENTION = timedelta(hours=24)


def home_view(request):

    featured_events = CommunityEvent.objects.filter(

        event_date__gte=timezone.localdate()

    ).order_by("event_date", "pk")[:2]

    return render(

        request,

        "home.html",

        {
            "featured_events": featured_events
        }

    )
# Generate a secure OTP hash
def otp_digest(token, code):

    return salted_hmac(

        "cleancity-registration-otp",

        f"{token}:{code}",

        algorithm="sha256"

    ).hexdigest()


# Generate and send OTP
def send_verification_code(record):

    now = timezone.now()

    # Cannot resend before expiry
    if record.send_count and now < record.expires_at:

        return "Please wait until your current OTP expires."

    # Reset OTP request limit after one hour
    if now - record.window_start >= timedelta(hours=1):

        record.window_start = now

        record.send_count = 0

    # Maximum five OTP requests per hour
    if record.send_count >= 5:

        return (
            "You have requested too many OTPs. "
            "Please try again later."
        )

    # Generate a new six-digit OTP
    while True:

        code = f"{secrets.randbelow(1000000):06d}"

        digest = otp_digest(record.token, code)

        if digest != record.code_hash:

            break

    # Send the OTP to the user's email
    sent = send_mail(

        subject="CleanCity Email Verification",

        message=(

            f"Your CleanCity verification code is: {code}\n\n"

            "This code will expire in 2 minutes.\n\n"

            "Do not share this verification code with anyone."

        ),

        from_email=(

            settings.EMAIL_HOST_USER

            or settings.DEFAULT_FROM_EMAIL

        ),

        recipient_list=[record.email],

        fail_silently=False

    )

    if sent != 1:

        raise OSError("Unable to send verification email.")

    # Save new OTP details
    record.code_hash = digest

    record.sent_at = timezone.now()

    record.expires_at = (
        record.sent_at + OTP_LIFETIME
    )

    record.send_count += 1

    # Reset incorrect attempts when a new code is generated
    record.attempts = 0

    record.save()

    return None


# Retrieve the current pending registration
def pending_for_session(request, lock=False):

    token = request.session.get(
        "pending_registration_token"
    )

    if not token:

        return None

    queryset = PendingRegistration.objects

    if lock:

        queryset = queryset.select_for_update()

    return queryset.filter(

        token=token,

        sent_at__gte=(
            timezone.now() - PENDING_RETENTION
        )

    ).first()


# User registration
@never_cache
def register_view(request):

    if request.user.is_authenticated:

        return redirect("home")

    form = RegisterForm(request.POST or None)

    if request.method == "POST" and form.is_valid():

        # Prepare user without saving into User table
        candidate = form.save(commit=False)

        email = candidate.email.lower()

        # Store registration details temporarily
        details = {

            "username": candidate.username,

            "full_name": candidate.full_name,

            "phone_number": candidate.phone_number,

            "address": candidate.address,

            # Already hashed by UserCreationForm
            "password": candidate.password

        }

        error = None

        try:

            with transaction.atomic():

                now = timezone.now()

                # Remove old abandoned registrations
                PendingRegistration.objects.filter(

                    sent_at__lt=(
                        now - PENDING_RETENTION
                    )

                ).delete()

                record, created = (

                    PendingRegistration.objects

                    .select_for_update()

                    .get_or_create(

                        email=email,

                        defaults={

                            "token": secrets.token_hex(32),

                            "details": details,

                            "expires_at": now,

                            "sent_at": now,

                            "window_start": now,

                        }

                    )

                )

                # Check for existing registered account
                if User.objects.filter(
                    email__iexact=email
                ).exists():

                    error = (
                        "An account with this email already exists."
                    )

                    if created:

                        record.delete()

                # Previous OTP is still valid
                elif not created and now < record.expires_at:

                    if request.session.get(
                        "pending_registration_token"
                    ) == record.token:

                        return redirect("verify_email")

                    error = (

                        "An OTP has already been sent. "

                        "Please wait until it expires."

                    )

                else:

                    record.details = details

                    old_token = record.token

                    record.token = secrets.token_hex(32)

                    error = send_verification_code(record)

                    if error:

                        record.token = old_token

                if not error:

                    token = record.token

        except (OSError, smtplib.SMTPException):

            error = (

                "Unable to send verification email. "

                "Please try again."

            )

        except IntegrityError:

            error = (

                "Unable to start registration. "

                "Please try again."

            )

        if error:

            form.add_error(None, error)

        else:

            request.session.cycle_key()

            request.session[
                "pending_registration_token"
            ] = token

            return redirect("verify_email")

    return render(

        request,

        "accounts/register.html",

        {"form": form}

    )


# Verify email OTP
@never_cache
def verify_email_view(request):

    if request.user.is_authenticated:

        return redirect("home")

    record = pending_for_session(request)

    if not record:

        return redirect("register")

    error = None

    verified_user = None

    if request.method == "POST":

        code = request.POST.get("otp", "").strip()

        try:

            with transaction.atomic():

                record = pending_for_session(
                    request,
                    lock=True
                )

                if not record:

                    return redirect("register")

                # Check whether OTP has expired
                if record.expires_at <= timezone.now():

                    error = (

                        "Your OTP has expired. "

                        "Please request a new OTP."

                    )

                # Maximum five incorrect attempts
                elif record.attempts >= 5:

                    error = (

                        "Too many incorrect attempts. "

                        "Please wait until the OTP expires."

                    )

                # Validate OTP
                elif (

                    len(code) != 6

                    or not code.isascii()

                    or not code.isdigit()

                    or not constant_time_compare(

                        record.code_hash,

                        otp_digest(record.token, code)

                    )

                ):

                    record.attempts += 1

                    record.save(
                        update_fields=["attempts"]
                    )

                    error = "Incorrect verification code."

                # Prevent duplicate accounts
                elif (

                    User.objects.filter(
                        email__iexact=record.email
                    ).exists()

                    or User.objects.filter(
                        username=record.details["username"]
                    ).exists()

                ):

                    error = (

                        "These account details are already in use. "

                        "Please register again."

                    )

                else:

                    # Create actual account only after verification
                    verified_user = User.objects.create(

                        email=record.email,

                        **record.details

                    )

                    # Delete temporary registration
                    record.delete()

        except IntegrityError:

            error = "These account details are already in use."

            verified_user = None

        # Login successfully verified user
        if verified_user is not None:

            request.session.pop(
                "pending_registration_token",
                None
            )

            login(

                request,

                verified_user,

                backend="django.contrib.auth.backends.ModelBackend"

            )

            messages.success(

                request,

                "Email verified successfully. Your account has been created."

            )

            return redirect("home")

    # Calculate remaining countdown time
    seconds_left = max(

        0,

        math.ceil(

            (
                record.expires_at - timezone.now()
            ).total_seconds()

        )

    )

    return render(

        request,

        "accounts/verify_email.html",

        {

            "email": record.email,

            "error": error,

            "seconds_left": seconds_left,

            "attempts_exhausted": record.attempts >= 5

        }

    )


# Resend OTP
@require_POST
@never_cache
def resend_otp_view(request):

    if request.user.is_authenticated:

        return redirect("home")

    try:

        with transaction.atomic():

            record = pending_for_session(
                request,
                lock=True
            )

            if not record:

                return redirect("register")

            error = send_verification_code(record)

        if error:

            messages.error(request, error)

        else:

            messages.success(

                request,

                "A new OTP has been sent to your email."

            )

    except (OSError, smtplib.SMTPException):

        messages.error(

            request,

            "Unable to send OTP. Please try again."

        )

    return redirect("verify_email")


# User login
def login_view(request):

    if request.user.is_authenticated:

        return redirect("home")

    form = LoginForm(

        request,

        data=request.POST or None

    )

    if request.method == "POST" and form.is_valid():

        login(request, form.get_user())

        return redirect("home")

    return render(

        request,

        "accounts/login.html",

        {"form": form}

    )


# User logout
@require_POST
def logout_view(request):

    logout(request)

    return redirect("login")


# User profile
@login_required
def profile_view(request):

    form = ProfileForm(

        request.POST or None,

        instance=request.user

    )

    saved = False

    if request.method == "POST" and form.is_valid():

        form.save()

        saved = True

    return render(

        request,

        "accounts/profile.html",

        {

            "form": form,

            "profile_saved": saved

        }

    )


# Change password
@login_required
def change_password_view(request):

    form = CustomPasswordChangeForm(

        request.user,

        request.POST or None

    )

    saved = False

    if request.method == "POST" and form.is_valid():

        user = form.save()

        update_session_auth_hash(request, user)

        saved = True

        form = CustomPasswordChangeForm(user)

    return render(

        request,

        "accounts/change_password.html",

        {

            "form": form,

            "password_saved": saved

        }

    )


# Password reset
def password_reset_view(request):

    form = CustomPasswordResetForm(
        request.POST or None
    )

    if request.method == "POST" and form.is_valid():

        form.save(

            request=request,

            use_https=request.is_secure(),

            email_template_name=(
                "accounts/password_reset_email.html"
            ),

            subject_template_name=(
                "accounts/password_reset_subject.txt"
            ),

        )

        return redirect("password_reset_done")

    return render(

        request,

        "accounts/password_reset_form.html",

        {"form": form}

    )


def password_reset_done_view(request):

    return render(

        request,

        "accounts/password_reset_done.html"

    )


def password_reset_confirm_view(
    request,
    uidb64,
    token
):

    try:

        user = User.objects.get(

            pk=urlsafe_base64_decode(uidb64).decode()

        )

    except (
        TypeError,
        ValueError,
        OverflowError,
        User.DoesNotExist
    ):

        user = None

    if (

        user is None

        or not default_token_generator.check_token(user, token)

    ):

        return render(

            request,

            "accounts/password_reset_confirm.html",

            {"validlink": False}

        )

    form = CustomSetPasswordForm(

        user,

        request.POST or None

    )

    if request.method == "POST" and form.is_valid():

        form.save()

        return redirect("password_reset_complete")

    return render(

        request,

        "accounts/password_reset_confirm.html",

        {

            "form": form,

            "validlink": True

        }

    )


def password_reset_complete_view(request):

    return render(

        request,

        "accounts/password_reset_complete.html"

    )


# Submit waste report
@login_required
def report_create_view(request):

    form = ReportForm(

        request.POST or None,

        request.FILES or None

    )

    if request.method == "POST" and form.is_valid():

        report = form.save(commit=False)

        report.user = request.user

        report.save()

        return redirect(

            "report_detail",

            pk=report.pk

        )

    return render(

        request,

        "reports/report_form.html",

        {"form": form}

    )


# User report list
@login_required
def report_list_view(request):

    reports = Report.objects.filter(

        user=request.user

    ).select_related("category")

    return render(

        request,

        "reports/report_list.html",

        {"reports": reports}

    )


# Report details
@login_required
@require_POST
def report_delete_view(request, pk):
    report = get_object_or_404(Report, pk=pk, user=request.user)
    if report.status == Report.Status.PENDING:
        report.photo.delete(save=False)
        if report.after_photo:
            report.after_photo.delete(save=False)
        report.delete()
    return redirect("report_list")


@login_required
def report_detail_view(request, pk):
    report = get_object_or_404(

        Report,

        pk=pk,

        user=request.user

    )

    return render(

        request,

        "reports/report_detail.html",

        {"report": report}

    )


# Notification list
@login_required
def notification_list_view(request):

    notifications = request.user.notifications.select_related(
        "report"
    )

    return render(

        request,

        "notifications/notification_list.html",

        {"notifications": notifications}

    )


# Open notification
@login_required
def notification_open_view(request, pk):

    notification = get_object_or_404(

        Notification,

        pk=pk,

        user=request.user

    )

    notification.is_read = True

    notification.save(
        update_fields=["is_read"]
    )

    return redirect(

        "report_detail",

        pk=notification.report.pk

    )


# Community event list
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

        "completed_events": completed_events

    }

    return render(

        request,

        "community_events.html",

        context

    )


# Join community event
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


# Play report audio securely
@login_required
@never_cache
def report_audio_view(request, pk):

    if request.user.is_staff:

        reports = Report.objects.all()

    else:

        reports = Report.objects.filter(
            user=request.user
        )

    report = get_object_or_404(

        reports,

        pk=pk

    )

    if not report.audio:

        raise Http404

    audio_types = {

        ".webm": "audio/webm",

        ".ogg": "audio/ogg",

        ".m4a": "audio/mp4",

        ".mp4": "audio/mp4",

        ".wav": "audio/wav",

        ".mp3": "audio/mpeg",

    }

    extension = Path(
        report.audio.name
    ).suffix.lower()

    content_type = audio_types.get(extension)

    if not content_type:

        raise Http404

    try:

        file = report.audio.open("rb")

    except FileNotFoundError:

        raise Http404

    response = FileResponse(

        file,

        content_type=content_type

    )

    response["X-Content-Type-Options"] = "nosniff"

    return response