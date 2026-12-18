from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.files.storage import FileSystemStorage
from django.utils import timezone
from pathlib import Path


def private_audio_storage():
    return FileSystemStorage(
        location=Path(settings.BASE_DIR) / "private_audio"
    )


class User(AbstractUser):

    full_name = models.CharField(max_length=150)

    email = models.EmailField(unique=True)

    address = models.CharField(max_length=255)

    phone_number = models.CharField(max_length=15)

    REQUIRED_FIELDS = ["email", "full_name"]

    def __str__(self):
        return self.full_name or self.username


class WasteCategory(models.Model):

    name = models.CharField(
        max_length=100,
        unique=True
    )

    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "Waste categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Report(models.Model):

    class Status(models.TextChoices):

        PENDING = "pending", "Pending"

        ACCEPTED = "accepted", "Accepted"

        REJECTED = "rejected", "Rejected"

        IN_PROGRESS = "in_progress", "In Progress"

        RESOLVED = "resolved", "Resolved"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reports"
    )

    category = models.ForeignKey(
        WasteCategory,
        on_delete=models.PROTECT,
        related_name="reports"
    )

    description = models.TextField()

    # Optional image
    photo = models.ImageField(
        upload_to="reports/before/",
        blank=True
    )

    # Optional audio
    audio = models.FileField(
        upload_to="reports/audio/",
        storage=private_audio_storage,
        blank=True
    )

    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6
    )

    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )

    admin_remarks = models.CharField(
        max_length=255,
        blank=True
    )

    after_photo = models.ImageField(
        upload_to="reports/after/",
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return (
            f"Report #{self.pk} - "
            f"{self.category} ({self.get_status_display()})"
        )


class Notification(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications"
    )

    report = models.ForeignKey(
        Report,
        on_delete=models.CASCADE,
        related_name="notifications"
    )

    message = models.CharField(max_length=255)

    is_read = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} - {self.message[:40]}"


class CommunityEvent(models.Model):

    title = models.CharField(max_length=200)

    photo = models.ImageField(
        upload_to="community_events/"
    )

    description = models.TextField()

    place_name = models.CharField(max_length=200)

    google_form_link = models.URLField(max_length=1000)

    event_date = models.DateField()

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-event_date", "-created_at"]

    @property
    def status(self):

        today = timezone.localdate()

        if self.event_date < today:
            return "completed"

        if self.event_date == today:
            return "ongoing"

        return "upcoming"

    @property
    def status_label(self):

        return {
            "upcoming": "Upcoming",
            "ongoing": "Happening Today",
            "completed": "Completed",
        }[self.status]

    @property
    def can_join(self):

        return self.event_date >= timezone.localdate()

    def __str__(self):

        return self.title


# Temporary registration before OTP verification
class PendingRegistration(models.Model):

    email = models.EmailField(unique=True)

    token = models.CharField(
        max_length=64,
        unique=True
    )

    details = models.JSONField()

    code_hash = models.CharField(
        max_length=64,
        blank=True
    )

    expires_at = models.DateTimeField()

    sent_at = models.DateTimeField()

    window_start = models.DateTimeField()

    send_count = models.PositiveSmallIntegerField(
        default=0
    )

    attempts = models.PositiveSmallIntegerField(
        default=0
    )

    def __str__(self):
        return self.email