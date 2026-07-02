from celery import shared_task
from .models import LendingGroup
from .services import run_solidarity_check

@shared_task
def run_nightly_solidarity_rules_sweep():
    """
    Celery Beat periodic task.
    Sweeps active groups nightly and enforces solidarity holds if defaults are flagged.
    """
    active_groups = LendingGroup.objects.filter(status='active')
    flagged_count = 0
    
    for group in active_groups:
        is_suspended = run_solidarity_check(group)
        if is_suspended:
            flagged_count += 1
            
    return f"Swept {active_groups.count()} groups. Placed {flagged_count} groups on suspension hold."