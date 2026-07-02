import uuid
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator

class LoanProduct(models.Model):
    name = models.CharField(max_length=100)
    min_amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(1000.00)])
    max_amount = models.DecimalField(max_digits=12, decimal_places=2)
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2, help_text="Annual interest rate in %")
    max_term_months = models.IntegerField(default=12)
    processing_fee_pct = models.DecimalField(max_digits=4, decimal_places=2, default=1.00)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} (Max: KES {self.max_amount})"

class Loan(models.Model):
    STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('under_review', 'Under Review'),
        ('approved', 'Approved'),
        ('disbursed', 'Disbursed'),
        ('active', 'Active'),
        ('overdue', 'Overdue'),
        ('closed', 'Closed'),
        ('rejected', 'Rejected'),
        ('cancelled', 'Cancelled'),
        ('defaulted', 'Defaulted'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    borrower = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='loans')
    product = models.ForeignKey(LoanProduct, on_delete=models.PROTECT, related_name='loans_issued')
    
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    term_months = models.IntegerField()
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2, help_text="Annual interest rate locked in snapshot")
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')


    group = models.ForeignKey(
        'groups.LendingGroup', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='associated_member_loans' )

    group_loan = models.ForeignKey(
        'groups.GroupLoan', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='member_sub_loans' )
    
    # Audit trail
    applied_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(blank=True, null=True)
    disbursed_at = models.DateTimeField(blank=True, null=True)
    closed_at = models.DateTimeField(blank=True, null=True)
    
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='loans_reviewed'
    )
    rejection_reason = models.TextField(blank=True, null=True)

    def save(self, *args, **kwargs):
        is_new = self._state.adding
        old_status = None
        
        if not is_new:
            # Query previous state from DB
            old_status = Loan.objects.filter(pk=self.pk).values_list('status', flat=True).first()

        super().save(*args, **kwargs)

        # Safeguard: Generate schedules automatically upon approval transition if they don't exist
        if self.status in ['approved', 'active', 'disbursed'] and (is_new or old_status != self.status):
            if not self.repayments.exists():
                from .utils import generate_reducing_balance_schedule
                from django.utils import timezone
                
                repayment_list = generate_reducing_balance_schedule(
                    amount=self.amount,
                    annual_rate=self.interest_rate,
                    term_months=self.term_months,
                    start_date=timezone.now().date() + timezone.timedelta(days=30)
                )

                for item in repayment_list:
                    RepaymentSchedule.objects.create(
                        loan=self,
                        due_date=item['due_date'],
                        principal=item['principal'],
                        interest=item['interest'],
                        total_due=item['total_due']
                    )

    def __str__(self):
        return f"Loan {self.id} - {self.borrower.phone} (KES {self.amount})"

class RepaymentSchedule(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('overdue', 'Overdue'),
        ('waived', 'Waived'),
    )

    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, related_name='repayments')
    due_date = models.DateField()
    principal = models.DecimalField(max_digits=12, decimal_places=2)
    interest = models.DecimalField(max_digits=12, decimal_places=2)
    total_due = models.DecimalField(max_digits=12, decimal_places=2)
    
    paid_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    paid_at = models.DateTimeField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    penalty_applied = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    class Meta:
        ordering = ['due_date']

    def __str__(self):
        return f"Repayment for {self.loan.id} due on {self.due_date}"