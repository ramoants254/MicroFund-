from decimal import Decimal
from django.utils import timezone
from apps.loans.models import Loan, RepaymentSchedule

def allocate_repayment_ledger(loan: Loan, amount_received: Decimal) -> Decimal:
    """
    Allocates incoming payments sequentially across outstanding repayment installments,
    covering the oldest pending items first. Returns any unused surplus.
    """
    remaining_pool = Decimal(str(amount_received))
    # Select pending or overdue repayment slots sequentially by due date
    installments = RepaymentSchedule.objects.filter(
        loan=loan, 
        status__in=['pending', 'overdue']
    ).order_by('due_date')

    for item in installments:
        if remaining_pool <= 0:
            break

        needed_for_completion = item.total_due - item.paid_amount
        if remaining_pool >= needed_for_completion:
            # Fully pay off this installment
            item.paid_amount = item.total_due
            item.status = 'paid'
            item.paid_at = timezone.now()
            item.save(update_fields=['paid_amount', 'status', 'paid_at'])
            remaining_pool -= needed_for_completion
        else:
            # Partially pay off this installment
            item.paid_amount += remaining_pool
            item.save(update_fields=['paid_amount'])
            remaining_pool = Decimal('0.00')

    # If all schedules are completely paid off, close the loan
    all_clear = not RepaymentSchedule.objects.filter(loan=loan).exclude(status='paid').exists()
    if all_clear:
        loan.status = 'closed'
        loan.closed_at = timezone.now()
        loan.save(update_fields=['status', 'closed_at'])

    return remaining_pool