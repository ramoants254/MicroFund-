from decimal import Decimal
from django.db.models import Sum
from django.utils import timezone
from .models import Loan, RepaymentSchedule

def calculate_portfolio_metrics() -> dict:
    """
    Computes system-wide credit and risk metrics:
    - Total Outstanding Portfolio Principal
    - PAR30 (Portfolio at Risk > 30 days)
    - PAR90 (Portfolio at Risk > 90 days)
    - Collection Rate (Amount Collected / Amount Due)
    """
    today = timezone.now().date()
    
    # 1. Total active outstanding portfolio principal
    total_outstanding_principal = Loan.objects.filter(
        status__in=['active', 'overdue']
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

    if total_outstanding_principal == 0:
        return {
            "total_outstanding_portfolio_principal": 0.00,
            "par_30_pct": 0.00,
            "par_90_pct": 0.00,
            "collection_rate_pct": 100.00
        }

    # 2. Portfolio at Risk (PAR) Calculations
    # Outstanding principal on active loans with payments overdue by > 30 or > 90 days
    overdue_30_days_ago = today - timezone.timedelta(days=30)
    overdue_90_days_ago = today - timezone.timedelta(days=90)

    par_30_loans_principal = Loan.objects.filter(
        status='overdue',
        repayments__status='overdue',
        repayments__due_date__lt=overdue_30_days_ago
    ).distinct().aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

    par_90_loans_principal = Loan.objects.filter(
        status='overdue',
        repayments__status='overdue',
        repayments__due_date__lt=overdue_90_days_ago
    ).distinct().aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

    # Convert to percentages
    par_30_pct = (par_30_loans_principal / total_outstanding_principal) * 100
    par_90_pct = (par_90_loans_principal / total_outstanding_principal) * 100

    # 3. Collection Rate
    total_repayments_due = RepaymentSchedule.objects.aggregate(total=Sum('total_due'))['total'] or Decimal('0.00')
    total_repayments_collected = RepaymentSchedule.objects.aggregate(total=Sum('paid_amount'))['total'] or Decimal('0.00')

    collection_rate_pct = 100.00
    if total_repayments_due > 0:
        collection_rate_pct = (total_repayments_collected / total_repayments_due) * 100

    return {
        "total_outstanding_portfolio_principal": float(total_outstanding_principal),
        "par_30_pct": round(float(par_30_pct), 2),
        "par_90_pct": round(float(par_90_pct), 2),
        "collection_rate_pct": round(float(collection_rate_pct), 2)
    }