from celery import shared_task
from django.contrib.auth import get_user_model
from django.utils import timezone
from decimal import Decimal
from .models import Loan, RepaymentSchedule

User = get_user_model()

@shared_task
def calculate_credit_score_task(user_id: str) -> int:
    """
    Executes scoring evaluations based on specified weights:
    - Internal repayment history: 35% (350 points)
    - KYC completeness status: 10% (100 points)
    - Default fallback minimum: 300 points
    """
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return 300

    score = 300  # Base initial credit floor

    # 1. KYC Completeness Score Check
    if user.kyc_status == 'verified':
        score += 100
    elif user.kyc_status == 'pending':
        score += 20

    # 2. Historical System Internal Performance
    past_loans = Loan.objects.filter(borrower=user)
    if past_loans.exists():
        total_loans = past_loans.count()
        closed_cleanly = past_loans.filter(status='closed').count()
        overdue_history = past_loans.filter(status__in=['overdue', 'defaulted']).count()

        if overdue_history == 0 and closed_cleanly > 0:
            score += 350
        elif overdue_history > 0:
            score -= (overdue_history * 75)
        else:
            # Scale proportionally for active loans with no overdue history
            score += min(150, total_loans * 50)

    # 3. Account Longevity Check
    longevity_days = (timezone.now() - user.created_at).days
    score += min(100, int(longevity_days / 3.65))

    # Cap score boundaries
    final_score = max(300, min(850, score))
    user.credit_score = final_score
    user.save(update_fields=['credit_score'])
    return final_score

@shared_task
def run_nightly_overdue_and_penalty_check() -> str:
    """
    Nightly Cron Worker execution block:
    1. Identifies and flags unpaid pending repayments past their due dates as overdue.
    2. Applies a late penalty (5% of outstanding principal per month) as per the business rules.
    """
    today = timezone.now().date()
    overdue_repayments = RepaymentSchedule.objects.filter(
        due_date__lt=today, 
        status='pending'
    )

    updated_loans = set()
    penalties_accrued = Decimal('0.00')

    for schedule in overdue_repayments:
        schedule.status = 'overdue'
        
        # Calculate late penalty: 5% of outstanding principal
        monthly_penalty_pct = Decimal('0.05')
        penalty_amount = (schedule.principal * monthly_penalty_pct).quantize(Decimal('0.01'))
        
        schedule.penalty_applied += penalty_amount
        schedule.total_due += penalty_amount
        schedule.save(update_fields=['status', 'penalty_applied', 'total_due'])

        # Flag the parent loan as overdue
        parent_loan = schedule.loan
        if parent_loan.status == 'active':
            parent_loan.status = 'overdue'
            parent_loan.save(update_fields=['status'])
            updated_loans.add(parent_loan.id)

        penalties_accrued += penalty_amount

    return f"Processed {overdue_repayments.count()} records. Accrued penalties: KES {penalties_accrued}. Updated loans: {list(updated_loans)}"


@shared_task
def disburse_loan_task(loan_id: str) -> dict:
    """
    Executes loan disbursement asynchronously.
    Triggers Mpesa B2C outbound payout and records a pending Payment transaction.
    """
    try:
        loan = Loan.objects.get(id=loan_id)
    except Loan.DoesNotExist:
        return {"status": "error", "message": f"Loan {loan_id} not found"}

    from apps.payments.mpesa_client import MpesaClient
    from apps.payments.models import Payment

    client = MpesaClient()
    try:
        response = client.disburse_b2c(
            phone=loan.borrower.phone,
            amount=loan.amount,
            reference=f"D-{loan.id.hex[:6].upper()}"
        )
        
        # Create a pending outbound payment ledger record
        Payment.objects.create(
            loan=loan,
            user=loan.borrower,
            amount=loan.amount,
            direction='outbound',
            status='pending',
            phone=loan.borrower.phone,
            checkout_request_id=response.get('OriginatorConversationID'),
            merchant_request_id=response.get('ConversationID')
        )
        return {"status": "dispatched", "response": response}
    except Exception as e:
        # If Safaricom B2C call fails immediately
        return {"status": "error", "message": str(e)}

