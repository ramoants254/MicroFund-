import uuid
from django.db import models
from django.conf import settings

class Notification(models.Model):
    CHANNEL_CHOICES = (
        ('email', 'Email'),
        ('sms', 'SMS'),
        ('push', 'Push Notification'),
    )
    STATUS_CHOICES = (
        ('queued', 'Queued'),
        ('sent', 'Dispatched Successfully'),
        ('failed', 'Delivery Failure'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    channel = models.CharField(max_length=15, choices=CHANNEL_CHOICES)
    
    event_type = models.CharField(max_length=100, help_text="e.g. loan_approved, repayment_due")
    subject = models.CharField(max_length=255, blank=True, null=True)
    body = models.TextField()
    
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='queued')
    retry_count = models.IntegerField(default=0)
    
    sent_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.channel.upper()} to {self.recipient.phone} - Status: {self.status.upper()}"