from django.contrib import admin
from django.utils import timezone
from .models import LoanProduct, Loan, RepaymentSchedule
from .utils import generate_reducing_balance_schedule

@admin.register(LoanProduct)
class LoanProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'min_amount', 'max_amount', 'interest_rate', 'max_term_months', 'is_active')
    list_filter = ('is_active',)

class RepaymentInline(admin.TabularInline):
    model = RepaymentSchedule
    extra = 0
    readonly_fields = ('due_date', 'principal', 'interest', 'total_due', 'paid_amount', 'paid_at', 'status', 'penalty_applied')

@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ('id', 'borrower', 'product', 'amount', 'status', 'applied_at')
    list_filter = ('status', 'product')
    inlines = [RepaymentInline]
    actions = ['approve_loan_application', 'reject_loan_application']

    @admin.action(description="Approve selected loan applications and generate amortization schedules")
    def approve_loan_application(self, request, queryset):
        for loan in queryset.filter(status='submitted'):
            loan.status = 'approved'
            loan.approved_at = timezone.now()
            loan.save(update_fields=['status', 'approved_at'])

            # Generate and save repayments
            repayment_list = generate_reducing_balance_schedule(
                amount=loan.amount,
                annual_rate=loan.interest_rate,
                term_months=loan.term_months,
                start_date=timezone.now().date() + timezone.timedelta(days=30)
            )

            for item in repayment_list:
                RepaymentSchedule.objects.create(
                    loan=loan,
                    due_date=item['due_date'],
                    principal=item['principal'],
                    interest=item['interest'],
                    total_due=item['total_due']
                )

    @admin.action(description="Reject selected loan applications")
    def reject_loan_application(self, request, queryset):
        queryset.filter(status='submitted').update(
            status='rejected',
            rejection_reason="Rejected by administrator via system actions."
        )