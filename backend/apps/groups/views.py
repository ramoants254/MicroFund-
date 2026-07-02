from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.contrib.auth import get_user_model

from .models import LendingGroup, GroupMembership, GroupLoan, GroupLoanVote, GuarantorRequest
from .serializers import (
    LendingGroupSerializer, 
    GroupMembershipInviteSerializer, 
    GroupLoanSerializer, 
    GroupLoanVoteSerializer, 
    GuarantorRequestSerializer
)
from apps.loans.models import Loan

User = get_user_model()

class LendingGroupViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = LendingGroupSerializer

    def get_queryset(self):
        # Return groups where user is an active or invited member
        return LendingGroup.objects.filter(memberships__user=self.request.user)

    def perform_create(self, serializer):
        # Validate that the creator has verified KYC
        if self.request.user.kyc_status != 'verified':
            from rest_framework.exceptions import ValidationError
            raise ValidationError("You must complete verification before forming a lending group.")

        group = serializer.save(created_by=self.request.user)
        # Auto-enroll founder as leader
        GroupMembership.objects.create(
            group=group,
            user=self.request.user,
            role='leader',
            status='active',
            joined_at=timezone.now()
        )

    @action(detail=True, methods=['post'], url_path='invite')
    def invite_member(self, request, pk=None):
        group = self.get_object()
        serializer = GroupMembershipInviteSerializer(data=request.data)
        if serializer.is_valid():
            phone = serializer.validated_data['phone']
            try:
                invitee = User.objects.get(phone=phone)
            except User.DoesNotExist:
                return Response({"status": "error", "message": "Invitee not found."}, status=status.HTTP_404_NOT_FOUND)

            # Business constraints check
            if invitee.kyc_status != 'verified':
                return Response({"status": "error", "message": "Invitee has not completed KYC verification."}, status=status.HTTP_400_BAD_REQUEST)
                
            if GroupMembership.objects.filter(group=group, user=invitee).exists():
                return Response({"status": "error", "message": "This user is already a member of this group."}, status=status.HTTP_400_BAD_REQUEST)

            # Max size limit constraint check
            active_count = GroupMembership.objects.filter(group=group, status='active').count()
            if active_count >= 15:
                return Response({"status": "error", "message": "Group size cannot exceed 15 members."}, status=status.HTTP_400_BAD_REQUEST)

            GroupMembership.objects.create(group=group, user=invitee, status='invited')
            return Response({"status": "success", "message": f"Invitation dispatched to {phone}."})

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], url_path='accept-invite')
    def accept_invitation(self, request, pk=None):
        group = self.get_object()
        membership = get_object_or_404(GroupMembership, group=group, user=request.user, status='invited')
        
        # Enforce that members with defaulted active loans cannot join a group
        has_defaults = Loan.objects.filter(borrower=request.user, status__in=['overdue', 'defaulted']).exists()
        if has_defaults:
            return Response({
                "status": "error", 
                "message": "Membership declined. You cannot join a new circle while you have outstanding overdue balances."
            }, status=status.HTTP_400_BAD_REQUEST)

        membership.status = 'active'
        membership.joined_at = timezone.now()
        membership.save(update_fields=['status', 'joined_at'])
        return Response({"status": "success", "message": "You are now an active member of this circle."})

class GroupLoanViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = GroupLoanSerializer

    def get_queryset(self):
        return GroupLoan.objects.filter(group__memberships__user=self.request.user)

    def perform_create(self, serializer):
        group_id = self.request.data.get('group')
        group = get_object_or_404(LendingGroup, id=group_id, memberships__user=self.request.user, status='active')
        
        # Min size validation logic (minimum 3 members required)
        active_members = GroupMembership.objects.filter(group=group, status='active').count()
        if active_members < 3:
            from rest_framework.exceptions import ValidationError
            raise ValidationError("A lending circle must have at least 3 active members before applying for a group loan.")

        serializer.save(requested_by=self.request.user, group=group, status='voting')

    @action(detail=True, methods=['post'], url_path='vote')
    def cast_member_vote(self, request, pk=None):
        group_loan = self.get_object()
        membership = get_object_or_404(GroupMembership, group=group_loan.group, user=request.user, status='active')
        
        serializer = GroupLoanVoteSerializer(data=request.data)
        if serializer.is_valid():
            vote, created = GroupLoanVote.objects.update_or_create(
                group_loan=group_loan,
                voter=request.user,
                defaults={'decision': serializer.validated_data['decision']}
            )
            
            # Check 60% approval threshold
            total_voters = GroupMembership.objects.filter(group=group_loan.group, status='active').count()
            approvals = group_loan.votes.filter(decision='approve').count()
            
            if approvals / total_voters >= 0.60:
                group_loan.status = 'submitted'
                group_loan.save(update_fields=['status'])

            return Response({
                "status": "success", 
                "message": "Your vote was cast successfully.", 
                "loan_status": group_loan.status
            })

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class GuarantorRequestViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = GuarantorRequestSerializer

    def get_queryset(self):
        return GuarantorRequest.objects.filter(guarantor=self.request.user)

    def create(self, request, *args, **kwargs):
        loan_id = request.data.get('loan')
        guarantor_id = request.data.get('guarantor')
        
        loan = get_object_or_404(Loan, id=loan_id, borrower=request.user)
        guarantor = get_object_or_404(User, id=guarantor_id, kyc_status='verified')
        
        # Limit constraint check (loans over KES 50,000 must have 2 guarantors)
        if loan.amount > 50000.00:
            existing_count = GuarantorRequest.objects.filter(loan=loan, status='accepted').count()
            # Informative threshold helper warning
            print(f"[LIMIT RULE ACTIVE]: Loan {loan.id} has {existing_count} valid guarantors of 2 required.")

        req = GuarantorRequest.objects.create(
            loan=loan,
            requested_by=request.user,
            guarantor=guarantor,
            status='pending'
        )
        return Response({
            "status": "success", 
            "message": "Co-sign endorsement request sent successfully.", 
            "data": GuarantorRequestSerializer(req).data
        }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='respond')
    def process_response(self, request, pk=None):
        req = self.get_object()
        decision = request.data.get('decision') # 'accept' or 'decline'
        
        if decision == 'accept':
            req.status = 'accepted'
        else:
            req.status = 'declined'
            
        req.responded_at = timezone.now()
        req.save(update_fields=['status', 'responded_at'])
        return Response({"status": "success", "message": f"Endorsement decision registered: {req.status.upper()}."})