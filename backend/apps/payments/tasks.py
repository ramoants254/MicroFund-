from celery import shared_task
from django.utils import timezone
from datetime import timedelta
from .models import Payment

@shared_task
def reconcile_stale_payment_records():
    """
    Celery Beat periodic worker task.
    Identifies and cancels pending transactions that have timed out past 20 minutes.
    """
    cutoff_time = timezone.now() - timedelta(minutes=20)
    stale_payments = Payment.objects.filter(
        status='pending', 
        created_at__lt=cutoff_time
    )
    
    total_reconciled = stale_payments.update(
        status='failed', 
        failure_reason="Transaction timed out without receiving validation from gateway."
    )
    return f"Successfully reconciled and marked {total_reconciled} stale transactions as failed."