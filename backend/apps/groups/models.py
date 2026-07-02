import uuid
from django.db import models
from django.conf import settings
from apps.loans.models import Loan

class LendingGroup(models.Model):
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('suspended', 'Suspended'), # Triggered automatically if solidarity mechanism flags defaults
        ('dissolved', 'Dissolved'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=150, unique=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='groups_founded')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.status.upper()})"

class GroupMembership(models.Model):
    ROLE_CHOICES = (
        ('leader', 'Group Leader'),
        ('member', 'Standard Member'),
    )
    STATUS_CHOICES = (
        ('invited', 'Invited'),
        ('active', 'Active'),
        ('declined', 'Declined'),
        ('removed', 'Removed'),
    )

    group = models.ForeignKey(LendingGroup, on_delete=models.CASCADE, related_name='memberships')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='group_memberships')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='member')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='invited')
    joined_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('group', 'user')

    def __str__(self):
        return f"{self.user.phone} in {self.group.name}"

class GroupLoan(models.Model):
    STATUS_CHOICES = (
        ('voting', 'Collective Voting'),
        ('submitted', 'Submitted to Underwriting'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('active', 'Active Circle'),
        ('closed', 'Closed Circle'),
        ('defaulted', 'Defaulted Circle'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    group = models.ForeignKey(LendingGroup, on_delete=models.CASCADE, related_name='group_loans')
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='group_loans_initiated')
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, help_text="Total allocation shared across members")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='voting')
    created_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return f"Group Loan {self.id} for {self.group.name}"

class GroupLoanVote(models.Model):
    VOTE_CHOICES = (
        ('approve', 'Approve Application'),
        ('reject', 'Reject Application'),
    )

    group_loan = models.ForeignKey(GroupLoan, on_delete=models.CASCADE, related_name='votes')
    voter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='group_loan_votes')
    decision = models.CharField(max_length=10, choices=VOTE_CHOICES)
    voted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('group_loan', 'voter')

    def __str__(self):
        return f"{self.voter.phone} voted {self.decision.upper()} on {self.group_loan.id}"

class GuarantorRequest(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending Approval'),
        ('accepted', 'Accepted Guarantee'),
        ('declined', 'Declined Guarantee'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, related_name='guarantor_requests')
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='guarantor_demands_sent')
    guarantor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='guarantor_demands_received')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        unique_together = ('loan', 'guarantor')

    def __str__(self):
        return f"Guarantor: {self.guarantor.phone} for Loan: {self.loan.id}"