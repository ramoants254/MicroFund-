import uuid
from django.db import models
from django.conf import settings
from apps.loans.models import Loan

class Payment(models.Model):
    CHANNEL_CHOICES = (
        ('mpesa', 'M-Pesa'),
        ('bank', 'Bank Transfer'),
        ('cash', 'Cash Desk'),
    )
    DIRECTION_CHOICES = (
        ('inbound', 'Inbound Repayment'),
        ('outbound', 'Outbound Disbursement'),
    )
    STATUS_CHOICES = (
        ('pending', 'Pending Verification'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, related_name='payments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='payments_made')
    
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    channel = models.CharField(max_length=20, choices=CHANNEL_CHOICES, default='mpesa')
    direction = models.CharField(max_length=20, choices=DIRECTION_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # M-Pesa metadata tracking
    phone = models.CharField(max_length=20)
    mpesa_receipt = models.CharField(max_length=50, unique=True, blank=True, null=True, help_text="Unique Safaricom ID")
    checkout_request_id = models.CharField(max_length=100, blank=True, null=True, unique=True)
    merchant_request_id = models.CharField(max_length=100, blank=True, null=True)
    
    failure_reason = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.direction.upper()} - KES {self.amount} ({self.status})"