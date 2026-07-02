from decimal import Decimal, ROUND_HALF_UP
from datetime import date, timedelta
from typing import List, Dict, Any

def generate_reducing_balance_schedule(
    amount: Decimal, 
    annual_rate: Decimal, 
    term_months: int, 
    start_date: date
) -> List[Dict[str, Any]]:
    """
    Generates a list of repayment installments using the reducing balance method.
    Interest for each period is calculated as: (Remaining Principal * Annual Rate) / 12.
    Principal is amortized equally across the specified number of months.
    """
    schedules = []
    remaining_principal = Decimal(str(amount))
    monthly_principal = (Decimal(str(amount)) / Decimal(term_months)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    monthly_rate = (Decimal(str(annual_rate)) / Decimal('100.00')) / Decimal('12.00')

    current_due_date = start_date

    for month in range(1, term_months + 1):
        # Calculate interest on the remaining balance
        interest_charge = (remaining_principal * monthly_rate).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        
        # Ensure exact balance match on the final payment installment
        if month == term_months:
            principal_charge = remaining_principal
        else:
            principal_charge = monthly_principal

        total_installment = principal_charge + interest_charge

        schedules.append({
            'due_date': current_due_date,
            'principal': principal_charge,
            'interest': interest_charge,
            'total_due': total_installment
        })

        remaining_principal -= principal_charge
        
        # Advance to the next calendar month (approximated as 30 days)
        current_due_date = current_due_date + timedelta(days=30)

    return schedules