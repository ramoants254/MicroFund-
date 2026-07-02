from celery import shared_task
from django.utils import timezone
from .models import Notification
from .services import dispatch_email_payload, dispatch_sms_payload

@shared_task(bind=True, max_retries=3)
def dispatch_notification_task(self, notification_id: str):
    """Async dispatch task that runs delivery logic across targeted notification channels."""
    try:
        notification = Notification.objects.get(id=notification_id)
    except Notification.DoesNotExist:
        return

    success = False
    if notification.channel == 'email':
        if notification.recipient.email:
            success = dispatch_email_payload(
                recipient_email=notification.recipient.email,
                subject=notification.subject or "MicroFund Update",
                html_body=notification.body
            )
    elif notification.channel == 'sms':
        success = dispatch_sms_payload(
            phone_number=notification.recipient.phone,
            message=notification.body
        )

    if success:
        notification.status = 'sent'
        notification.sent_at = timezone.now()
        notification.save(update_fields=['status', 'sent_at'])
    else:
        notification.retry_count += 1
        if notification.retry_count < 3:
            notification.save(update_fields=['retry_count'])
            # Retry with exponential backoff
            self.retry(countdown=60 * (2 ** notification.retry_count))
        else:
            notification.status = 'failed'
            notification.save(update_fields=['status'])

@shared_task
def run_daily_repayment_reminders():
    """
    Periodic reminder cron sweep:
    Queries repayment schedules due in exactly 3 days and sends SMS reminders to borrowers.
    """
    from apps.loans.models import RepaymentSchedule
    target_date = timezone.now().date() + timezone.timedelta(days=3)
    upcoming_schedules = RepaymentSchedule.objects.filter(
        due_date=target_date, 
        status='pending'
    )

    reminders_sent = 0
    for schedule in upcoming_schedules:
        borrower = schedule.loan.borrower
        message_body = (
            f"Hello, this is a friendly reminder that your MicroFund repayment of "
            f"KES {schedule.total_due} is due on {schedule.due_date}. Thank you."
        )
        
        # Dispatch SMS
        from .services import create_system_notification
        create_system_notification(
            recipient=borrower,
            channel='sms',
            event_type='repayment_reminder_3_day',
            subject=None,
            body=message_body
        )
        reminders_sent += 1

    return f"Enqueued {reminders_sent} repayment reminders for delivery."