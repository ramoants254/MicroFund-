"""
Tests for the groups app:
- Create lending group (KYC gate)
- Invite and accept members
- Solidarity lock (suspension on member default)
- Group loan proposal and voting (60% threshold)
- Guarantor request and response
"""
import pytest
from decimal import Decimal
from rest_framework.test import APIClient


@pytest.fixture
def api_client():
    return APIClient()


def _login(api_client, user):
    resp = api_client.post(
        "/api/auth/login/",
        {"phone": user.phone, "password": "testpass123"},
        format="json",
    )
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['data']['access']}")
    return client


@pytest.fixture
def client1(api_client, borrower):
    return _login(api_client, borrower)


@pytest.fixture
def client2(api_client, borrower2):
    return _login(api_client, borrower2)


@pytest.fixture
def client3(api_client, borrower3):
    return _login(api_client, borrower3)


@pytest.fixture
def group_with_leader(db, borrower):
    """A lending group already created with borrower as leader."""
    from apps.groups.models import LendingGroup, GroupMembership
    from django.utils import timezone
    group = LendingGroup.objects.create(name="Test Circle", created_by=borrower)
    GroupMembership.objects.create(
        group=group, user=borrower, role="leader", status="active", joined_at=timezone.now()
    )
    return group


@pytest.fixture
def group_with_3_members(db, borrower, borrower2, borrower3, group_with_leader):
    """A lending group with 3 active members (the minimum for a group loan)."""
    from apps.groups.models import GroupMembership
    from django.utils import timezone
    GroupMembership.objects.create(
        group=group_with_leader, user=borrower2, role="member",
        status="active", joined_at=timezone.now()
    )
    GroupMembership.objects.create(
        group=group_with_leader, user=borrower3, role="member",
        status="active", joined_at=timezone.now()
    )
    return group_with_leader


# ── Group Creation ────────────────────────────────────────────────────────────

class TestGroupCreation:
    def test_verified_user_can_create_group(self, client1, db):
        """A KYC-verified borrower can create a new lending group."""
        response = client1.post(
            "/api/groups/", {"name": "My Borrowing Circle"}, format="json"
        )
        assert response.status_code == 201

    def test_unverified_user_cannot_create_group(self, api_client, db):
        """A user without KYC verification cannot create a group."""
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user = User.objects.create_user(
            phone="+254711000001", password="testpass123",
            kyc_status="pending", is_phone_verified=True
        )
        client = _login(api_client, user)
        response = client.post(
            "/api/groups/", {"name": "Unverified Circle"}, format="json"
        )
        assert response.status_code == 400

    def test_creator_auto_enrolled_as_leader(self, client1, borrower, db):
        """The group creator is automatically enrolled as leader."""
        from apps.groups.models import GroupMembership
        client1.post("/api/groups/", {"name": "Leadership Test Circle"}, format="json")
        membership = GroupMembership.objects.filter(
            user=borrower, role="leader", status="active"
        )
        assert membership.exists()

    def test_duplicate_group_name_rejected(self, client1, group_with_leader):
        """Creating a group with an already-taken name returns 400."""
        response = client1.post(
            "/api/groups/", {"name": "Test Circle"}, format="json"
        )
        assert response.status_code == 400


# ── Member Invitation ─────────────────────────────────────────────────────────

class TestMemberInvitation:
    def test_leader_can_invite_verified_member(self, client1, borrower2, group_with_leader):
        """Group leader can invite a KYC-verified user by phone number."""
        response = client1.post(
            f"/api/groups/{group_with_leader.id}/invite/",
            {"phone": borrower2.phone},
            format="json",
        )
        assert response.status_code == 200
        assert response.data["status"] == "success"

    def test_cannot_invite_unverified_user(self, client1, group_with_leader, db):
        """Inviting a user with pending KYC fails."""
        from django.contrib.auth import get_user_model
        User = get_user_model()
        unverified = User.objects.create_user(
            phone="+254711999999", password="testpass123", kyc_status="pending"
        )
        response = client1.post(
            f"/api/groups/{group_with_leader.id}/invite/",
            {"phone": unverified.phone},
            format="json",
        )
        assert response.status_code == 400

    def test_cannot_invite_nonexistent_user(self, client1, group_with_leader):
        """Inviting a phone not in the system returns 404."""
        response = client1.post(
            f"/api/groups/{group_with_leader.id}/invite/",
            {"phone": "+254700000000"},
            format="json",
        )
        assert response.status_code == 404

    def test_cannot_invite_existing_member(self, client1, borrower, group_with_leader):
        """Inviting an already-active member returns 400."""
        # borrower is already the leader (active)
        response = client1.post(
            f"/api/groups/{group_with_leader.id}/invite/",
            {"phone": borrower.phone},
            format="json",
        )
        assert response.status_code == 400


# ── Invitation Acceptance ─────────────────────────────────────────────────────

class TestAcceptInvitation:
    def test_invited_member_can_accept(self, client1, client2, borrower2, group_with_leader):
        """An invited member can accept their invitation."""
        from apps.groups.models import GroupMembership
        GroupMembership.objects.create(
            group=group_with_leader, user=borrower2, status="invited"
        )
        response = client2.post(
            f"/api/groups/{group_with_leader.id}/accept-invite/"
        )
        assert response.status_code == 200
        membership = GroupMembership.objects.get(group=group_with_leader, user=borrower2)
        assert membership.status == "active"

    def test_member_with_defaults_cannot_join(self, client2, borrower2, group_with_leader, loan_product, db):
        """A member with overdue loans cannot accept a group invitation."""
        from apps.groups.models import GroupMembership
        from apps.loans.models import Loan
        Loan.objects.create(
            borrower=borrower2, product=loan_product,
            amount="5000.00", term_months=3, interest_rate="15.00", status="overdue"
        )
        GroupMembership.objects.create(
            group=group_with_leader, user=borrower2, status="invited"
        )
        response = client2.post(
            f"/api/groups/{group_with_leader.id}/accept-invite/"
        )
        assert response.status_code == 400


# ── Solidarity Mechanism ──────────────────────────────────────────────────────

class TestSolidarityMechanism:
    def test_group_suspended_when_member_defaults(self, db, group_with_3_members, borrower2, loan_product):
        """Solidarity check suspends the group if any member has overdue repayments."""
        from apps.loans.models import Loan, RepaymentSchedule
        from apps.groups.services import run_solidarity_check
        from django.utils import timezone

        loan = Loan.objects.create(
            borrower=borrower2, product=loan_product,
            amount="5000.00", term_months=3, interest_rate="15.00", status="active"
        )
        RepaymentSchedule.objects.create(
            loan=loan,
            due_date=timezone.now().date() - timezone.timedelta(days=5),
            principal=Decimal("1500.00"), interest=Decimal("18.75"),
            total_due=Decimal("1518.75"), status="overdue"
        )

        was_suspended = run_solidarity_check(group_with_3_members)
        group_with_3_members.refresh_from_db()

        assert was_suspended is True
        assert group_with_3_members.status == "suspended"

    def test_group_reinstated_when_defaults_cleared(self, db, group_with_3_members):
        """Group automatically returns to active when overdue schedules are resolved."""
        from apps.groups.services import run_solidarity_check

        # Force group into suspended state
        group_with_3_members.status = "suspended"
        group_with_3_members.save()

        # No overdue repayments exist for members → should reinstate
        run_solidarity_check(group_with_3_members)
        group_with_3_members.refresh_from_db()
        assert group_with_3_members.status == "active"


# ── Group Loan Voting ─────────────────────────────────────────────────────────

class TestGroupLoanVoting:
    def test_group_loan_moves_to_submitted_at_60pct(
        self, client1, client2, client3, group_with_3_members, borrower
    ):
        """Group loan advances to submitted when ≥ 60% members approve."""
        from apps.groups.models import GroupLoan

        # Create a group loan
        resp = client1.post(
            "/api/group-loans/",
            {"group": str(group_with_3_members.id), "total_amount": "30000.00"},
            format="json",
        )
        assert resp.status_code == 201, resp.data
        loan_id = resp.data["id"]

        # 2 out of 3 members vote approve (66.7% ≥ 60%)
        r1 = client1.post(
            f"/api/group-loans/{loan_id}/vote/", {"decision": "approve"}, format="json"
        )
        r2 = client2.post(
            f"/api/group-loans/{loan_id}/vote/", {"decision": "approve"}, format="json"
        )
        assert r1.status_code == 200
        assert r2.status_code == 200

        group_loan = GroupLoan.objects.get(id=loan_id)
        assert group_loan.status == "submitted"

    def test_group_loan_stays_voting_below_threshold(
        self, client1, client2, client3, group_with_3_members
    ):
        """Group loan stays in voting when fewer than 60% approve."""
        from apps.groups.models import GroupLoan

        resp = client1.post(
            "/api/group-loans/",
            {"group": str(group_with_3_members.id), "total_amount": "30000.00"},
            format="json",
        )
        loan_id = resp.data["id"]

        # Only 1 out of 3 votes approve (33% < 60%)
        client1.post(
            f"/api/group-loans/{loan_id}/vote/", {"decision": "approve"}, format="json"
        )

        group_loan = GroupLoan.objects.get(id=loan_id)
        assert group_loan.status == "voting"

    def test_cannot_create_group_loan_with_fewer_than_3_members(
        self, client1, db, borrower, borrower2
    ):
        """Group loan creation requires at least 3 active members."""
        from apps.groups.models import LendingGroup, GroupMembership
        from django.utils import timezone

        small_group = LendingGroup.objects.create(name="Small Circle", created_by=borrower)
        GroupMembership.objects.create(
            group=small_group, user=borrower, role="leader",
            status="active", joined_at=timezone.now()
        )
        GroupMembership.objects.create(
            group=small_group, user=borrower2, role="member",
            status="active", joined_at=timezone.now()
        )

        response = client1.post(
            "/api/group-loans/",
            {"group": str(small_group.id), "total_amount": "30000.00"},
            format="json",
        )
        assert response.status_code == 400


# ── Guarantor Requests ────────────────────────────────────────────────────────

class TestGuarantorRequests:
    def test_borrower_can_request_guarantor(self, client1, borrower, borrower2, active_loan):
        """A borrower can send a guarantor co-sign request to another verified user."""
        response = client1.post(
            "/api/guarantors/",
            {"loan": str(active_loan.id), "guarantor": str(borrower2.id)},
            format="json",
        )
        assert response.status_code == 201
        assert response.data["status"] == "success"

    def test_guarantor_can_accept_request(self, client2, borrower, borrower2, active_loan):
        """The guarantor can accept a pending co-sign request."""
        from apps.groups.models import GuarantorRequest
        from django.utils import timezone

        req = GuarantorRequest.objects.create(
            loan=active_loan,
            requested_by=borrower,
            guarantor=borrower2,
            status="pending",
        )
        response = client2.post(
            f"/api/guarantors/{req.id}/respond/",
            {"decision": "accept"},
            format="json",
        )
        assert response.status_code == 200
        req.refresh_from_db()
        assert req.status == "accepted"
        assert req.responded_at is not None

    def test_guarantor_can_decline_request(self, client2, borrower, borrower2, active_loan):
        """The guarantor can decline a pending co-sign request."""
        from apps.groups.models import GuarantorRequest

        req = GuarantorRequest.objects.create(
            loan=active_loan,
            requested_by=borrower,
            guarantor=borrower2,
            status="pending",
        )
        response = client2.post(
            f"/api/guarantors/{req.id}/respond/",
            {"decision": "decline"},
            format="json",
        )
        req.refresh_from_db()
        assert req.status == "declined"
