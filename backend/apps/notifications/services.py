import os
import requests
from django.conf import settings
from django.core.mail import send_mail
from .models import Notification

def dispatch_email_payload(recipient_email: str, subject: str, html_body: str) -> bool:
    """Dispatches Dynamic dynamic messages using SendGrid's email API or fallback SMPT."""
    if settings.SENDGRID_API_KEY == "placeholder_sendgrid_key":
        print(f"\n✉️ --- [MOCK EMAIL TELEMETRY] ---")
        print(f"To: {recipient_email}")
        print(f"Subject: {subject}")
        print(f"Content: {html_body[:100]}...")
        print(f"✉️ ------------------------------\n")
        return True

    try:
        # Utilizing standard Django SMTP wrappers pointing to SendGrid SMTP configurations
        send_mail(
            subject=subject,
            message=html_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            fail_silently=False,
            html_message=html_body
        )
        return True
    except Exception as error:
        print(f"[SENDGRID EMAIL DISPATCH ERROR]: {error}")
        return False

def dispatch_sms_payload(phone_number: str, message: str) -> bool:
    """Dispatches SMS messages via Africa's Talking gateways."""
    username = os.environ.get("AT_USERNAME", "sandbox")
    api_key = os.environ.get("AT_API_KEY")

    if not api_key or username == "sandbox":
        print(f"\n📱 --- [MOCK SMS TELEMETRY] ---")
        print(f"Destination: {phone_number}")
        print(f"Message: {message}")
        print(f"📱 -----------------------------\n")
        return True

    try:
        import africastalking
        africastalking.initialize(username, api_key)
        sms = africastalking.SMS
        sender_id = os.environ.get("AT_SENDER_ID", "MicroFund")
        sms.send(message, [phone_number], sender_id)
        return True
    except Exception as error:
        print(f"[AFRICAS TALKING SMS DISPATCH ERROR]: {error}")
        return False

def create_system_notification(recipient, channel: str, event_type: str, subject: str, body: str):
    """Enqueues a system notification tracking record and queues it for async delivery."""
    notification = Notification.objects.create(
        recipient=recipient,
        channel=channel,
        event_type=event_type,
        subject=subject,
        body=body,
        status='queued'
    )
    # Import inside function scope to prevent circular dependencies
    from .tasks import dispatch_notification_task
    dispatch_notification_task.delay(str(notification.id))