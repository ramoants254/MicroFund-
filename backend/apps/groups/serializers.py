from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import LendingGroup, GroupMembership, GroupLoan, GroupLoanVote, GuarantorRequest

User = get_user_model()

class GroupMemberSerializer(serializers.ModelSerializer):
    phone = serializers.CharField(source='user.phone', read_only=True)
    kyc_status = serializers.CharField(source='user.kyc_status', read_only=True)

    class Meta:
        model = GroupMembership
        fields = ['id', 'user', 'phone', 'role', 'status', 'kyc_status', 'joined_at']
        read_only_fields = ['id', 'status', 'joined_at']

class LendingGroupSerializer(serializers.ModelSerializer):
    members = GroupMemberSerializer(source='memberships', many=True, read_only=True)

    class Meta:
        model = LendingGroup
        fields = ['id', 'name', 'status', 'created_by', 'created_at', 'members']
        read_only_fields = ['id', 'status', 'created_by', 'created_at', 'members']

class GroupMembershipInviteSerializer(serializers.Serializer):
    phone = serializers.CharField()

class GroupLoanSerializer(serializers.ModelSerializer):
    votes_summary = serializers.SerializerMethodField()

    class Meta:
        model = GroupLoan
        fields = ['id', 'group', 'requested_by', 'total_amount', 'status', 'created_at', 'votes_summary']
        read_only_fields = ['id', 'requested_by', 'status', 'created_at', 'votes_summary']

    def get_votes_summary(self, obj):
        total_eligible = GroupMembership.objects.filter(group=obj.group, status='active').count()
        approvals = obj.votes.filter(decision='approve').count()
        rejections = obj.votes.filter(decision='reject').count()
        return {
            "eligible_voters": total_eligible,
            "approved_votes": approvals,
            "rejected_votes": rejections,
            "approval_rate_pct": (approvals / total_eligible * 100) if total_eligible > 0 else 0
        }

class GroupLoanVoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = GroupLoanVote
        fields = ['decision']

class GuarantorRequestSerializer(serializers.ModelSerializer):
    borrower_phone = serializers.CharField(source='requested_by.phone', read_only=True)
    loan_amount = serializers.DecimalField(source='loan.amount', max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = GuarantorRequest
        fields = ['id', 'loan', 'borrower_phone', 'loan_amount', 'guarantor', 'status', 'created_at']
        read_only_fields = ['id', 'loan_amount', 'borrower_phone', 'status', 'created_at']