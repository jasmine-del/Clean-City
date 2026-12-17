import logging

from django.conf import settings
from django.core.mail import send_mail
from django.core.mail import BadHeaderError
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver

from .models import Report, Notification

logger = logging.getLogger(__name__)

# Only these statuses trigger a notification and an email
STATUS_MESSAGES = {
    "rejected": "Your report #{id} was rejected.",
    "resolved": "Your report #{id} has been resolved. Open it to see the before and after photos.",
}


@receiver(pre_save, sender=Report)
def remember_old_status(sender, instance, **kwargs):
    if instance.pk:
        instance._old_status = Report.objects.filter(pk=instance.pk).values_list("status", flat=True).first()
    else:
        instance._old_status = None


@receiver(post_save, sender=Report)
def notify_on_status_change(sender, instance, created, **kwargs):
    old_status = getattr(instance, "_old_status", None)
    if created or old_status is None or old_status == instance.status:
        return

    if instance.status not in STATUS_MESSAGES:
        return

    message = STATUS_MESSAGES[instance.status].format(id=instance.pk)
    if instance.admin_remarks:
        message += f" Note: {instance.admin_remarks}"

    Notification.objects.create(user=instance.user, report=instance, message=message)

    try:
        send_mail(
            subject=f"CleanCity: update on report #{instance.pk}",
            message=message,
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[instance.user.email],
            fail_silently=False,
        )
    except BadHeaderError:
        logger.error("Invalid email header for report #%s", instance.pk)
    except Exception:
        logger.exception("Failed to send status email for report #%s", instance.pk)