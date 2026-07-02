from django.utils import timezone
from .models import LendingGroup, GroupMembership
from apps.loans.models import Loan, RepaymentSchedule

def run_solidarity_check(group: LendingGroup) -> bool:
    """
    Evaluates mutual accountability across the borrowing circle.
    If any member of the group has an active, overdue repayment schedule, 
    the entire group status transitions to 'suspended' immediately.
    """
    active_member_ids = GroupMembership.objects.filter(
        group=group, 
        status='active'
    ).values_list('user_id', flat=True)

    # Check for overdue schedules belonging to any active group member
    has_defaults = RepaymentSchedule.objects.filter(
        loan__borrower_id__in=active_member_ids,
        status='overdue'
    ).exists()

    if has_defaults and group.status == 'active':
        group.status = 'suspended'
        group.save(update_fields=['status'])
        return True
    elif not has_defaults and group.status == 'suspended':
        group.status = 'active'
        group.save(update_fields=['status'])
        return False
        
    return group.status == 'suspended'