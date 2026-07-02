"""
Tests for the loans app:
- Loan product listing
- Loan application (create, list, retrieve)
- Loan approval and rejection (officer/admin only)
- Loan calculator API
- Amortization schedule generation
- Repayment schedule utils
- Nightly overdue + penalty task
- Analytics metrics
"""
import pytest
from decimal import Decimal
from rest_framework.test import APIClient


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def auth_client(api_client, borrower):
    resp = api_client.post(
        "/api/auth/login/",
        {"phone": borrower.phone, "password": "testpass123"},
        format="json",
    )
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['data']['access']}")
    return api_client


@pytest.fixture
def officer_client(api_client, loan_officer):
    resp = api_client.post(
        "/api/auth/login/",
        {"phone": loan_officer.phone, "password": "testpass123"},
        format="json",
    )
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['data']['access']}")
    return api_client


# ── Loan Products ─────────────────────────────────────────────────────────────

class TestLoanProducts:
    def test_list_products_public(self, api_client, loan_product):
        """Anyone can list active loan products."""
        response = api_client.get("/api/loans/products/")
        assert response.status_code == 200
        assert len(response.data) >= 1

    def test_inactive_product_excluded(self, api_client, db, loan_product):
        """Inactive products do not appear in the public listing."""
        from apps.loans.models import LoanProduct
        LoanProduct.objects.create(
            name="Inactive Product",
            min_amount="500.00",
            max_amount="5000.00",
            interest_rate="20.00",
            max_term_months=6,
            is_active=False,
        )
        response = api_client.get("/api/loans/products/")
        names = [p["name"] for p in response.data]
        assert "Inactive Product" not in names


# ── Loan Calculator ───────────────────────────────────────────────────────────

class TestLoanCalculator:
    def test_calculator_returns_schedule(self, api_client, loan_product):
        """POST to the calculator returns an amortization table."""
        response = api_client.post(
            "/api/loans/calculator/",
            {
                "product_id": loan_product.id,
                "amount": "10000.00",
                "term_months": 3,
            },
            format="json",
        )
        assert response.status_code == 200
        assert response.data["status"] == "success"
        schedule = response.data["data"]["amortization_table"]
        assert len(schedule) == 3
        assert "principal" in schedule[0]
        assert "interest" in schedule[0]
        assert "total_due" in schedule[0]

    def test_calculator_invalid_product(self, api_client, db):
        """Non-existent product_id returns 404."""
        response = api_client.post(
            "/api/loans/calculator/",
            {"product_id": 9999, "amount": "5000.00", "term_months": 3},
            format="json",
        )
        assert response.status_code == 404


# ── Reducing Balance Utils ────────────────────────────────────────────────────

class TestAmortizationUtils:
    def test_schedule_length_matches_term(self):
        """Generated schedule length equals term_months."""
        from datetime import date
        from apps.loans.utils import generate_reducing_balance_schedule
        schedule = generate_reducing_balance_schedule(
            amount=Decimal("12000.00"),
            annual_rate=Decimal("15.00"),
            term_months=12,
            start_date=date(2026, 1, 1),
        )
        assert len(schedule) == 12

    def test_total_principal_equals_loan_amount(self):
        """Sum of principal across all installments equals the loan amount."""
        from datetime import date
        from apps.loans.utils import generate_reducing_balance_schedule
        amount = Decimal("10000.00")
        schedule = generate_reducing_balance_schedule(
            amount=amount,
            annual_rate=Decimal("12.00"),
            term_months=6,
            start_date=date(2026, 1, 1),
        )
        total_principal = sum(Decimal(str(item["principal"])) for item in schedule)
        assert abs(total_principal - amount) < Decimal("0.10")  # Allow rounding tolerance

    def test_interest_decreases_over_time(self):
        """In a reducing-balance schedule, interest decreases month by month."""
        from datetime import date
        from apps.loans.utils import generate_reducing_balance_schedule
        schedule = generate_reducing_balance_schedule(
            amount=Decimal("50000.00"),
            annual_rate=Decimal("15.00"),
            term_months=6,
            start_date=date(2026, 1, 1),
        )
        interests = [item["interest"] for item in schedule]
        assert interests[0] >= interests[-1]


# ── Loan Applications ─────────────────────────────────────────────────────────

class TestLoanApplications:
    def test_create_loan_application(self, auth_client, loan_product):
        """Authenticated borrower can submit a loan application."""
        response = auth_client.post(
            "/api/loans/applications/",
            {
                "product": loan_product.id,
                "amount": "10000.00",
                "term_months": 3,
            },
            format="json",
        )
        assert response.status_code == 201
        assert response.data["status"] == "success"

    def test_list_own_loans(self, auth_client, approved_loan):
        """Borrower only sees their own loans."""
        response = auth_client.get("/api/loans/applications/")
        assert response.status_code == 200
        ids = [loan["id"] for loan in response.data]
        assert str(approved_loan.id) in ids

    def test_list_loans_unauthenticated(self, api_client):
        """Unauthenticated request returns 401."""
        response = api_client.get("/api/loans/applications/")
        assert response.status_code == 401

    def test_amount_below_minimum_rejected(self, auth_client, loan_product):
        """Amount below product minimum fails validation."""
        response = auth_client.post(
            "/api/loans/applications/",
            {"product": loan_product.id, "amount": "100.00", "term_months": 3},
            format="json",
        )
        assert response.status_code == 400

    def test_term_exceeds_maximum_rejected(self, auth_client, loan_product):
        """Term exceeding product max_term_months fails validation."""
        response = auth_client.post(
            "/api/loans/applications/",
            {"product": loan_product.id, "amount": "10000.00", "term_months": 99},
            format="json",
        )
        assert response.status_code == 400


# ── Loan Approval / Rejection ─────────────────────────────────────────────────

class TestLoanDecisions:
    def test_officer_can_approve_submitted_loan(self, officer_client, db, borrower, loan_product):
        """Loan officer can approve a submitted loan."""
        from apps.loans.models import Loan
        loan = Loan.objects.create(
            borrower=borrower,
            product=loan_product,
            amount="10000.00",
            term_months=3,
            interest_rate="15.00",
            status="submitted",
        )
        response = officer_client.post(f"/api/loans/applications/{loan.id}/approve/")
        assert response.status_code == 200
        loan.refresh_from_db()
        assert loan.status == "approved"

    def test_borrower_cannot_approve_loan(self, auth_client, db, borrower, loan_product):
        """A borrower cannot approve loans (permission denied)."""
        from apps.loans.models import Loan
        loan = Loan.objects.create(
            borrower=borrower,
            product=loan_product,
            amount="10000.00",
            term_months=3,
            interest_rate="15.00",
            status="submitted",
        )
        response = auth_client.post(f"/api/loans/applications/{loan.id}/approve/")

        assert response.status_code == 403

    def test_officer_can_reject_submitted_loan(self, officer_client, db, borrower, loan_product):
        """Loan officer can reject a submitted loan with a reason."""
        from apps.loans.models import Loan
        loan = Loan.objects.create(
            borrower=borrower,
            product=loan_product,
            amount="10000.00",
            term_months=3,
            interest_rate="15.00",
            status="submitted",
        )
        response = officer_client.post(
            f"/api/loans/applications/{loan.id}/reject/",
            {"reason": "Credit score too low."},
            format="json",
        )
        assert response.status_code == 200
        loan.refresh_from_db()
        assert loan.status == "rejected"
        assert loan.rejection_reason == "Credit score too low."

    def test_cannot_approve_non_submitted_loan(self, officer_client, approved_loan):
        """Trying to approve a non-submitted loan returns 400."""
        response = officer_client.post(
            f"/api/loans/applications/{approved_loan.id}/approve/"
        )
        assert response.status_code == 400


# ── Repayment Schedule Auto-generation ───────────────────────────────────────

class TestRepaymentScheduleGeneration:
    def test_schedule_generated_on_approval(self, db, officer_client, borrower, loan_product):
        """Approving a loan automatically generates repayment installments."""
        from apps.loans.models import Loan, RepaymentSchedule
        loan = Loan.objects.create(
            borrower=borrower,
            product=loan_product,
            amount="12000.00",
            term_months=3,
            interest_rate="15.00",
            status="submitted",
        )
        officer_client.post(f"/api/loans/applications/{loan.id}/approve/")
        count = RepaymentSchedule.objects.filter(loan=loan).count()
        assert count == 3


# ── Nightly Overdue Task ──────────────────────────────────────────────────────

class TestNightlyOverdueTask:
    def test_flags_overdue_repayments(self, db, active_loan):
        """Nightly task flags past-due repayments and applies penalty."""
        from apps.loans.models import RepaymentSchedule
        from apps.loans.tasks import run_nightly_overdue_and_penalty_check
        from django.utils import timezone

        # Create a repayment that was due in the past
        schedule = RepaymentSchedule.objects.create(
            loan=active_loan,
            due_date=timezone.now().date() - timezone.timedelta(days=5),
            principal=Decimal("3000.00"),
            interest=Decimal("37.50"),
            total_due=Decimal("3037.50"),
            status="pending",
        )
        # Call the underlying function directly (bypasses Celery)
        run_nightly_overdue_and_penalty_check()
        schedule.refresh_from_db()
        assert schedule.status == "overdue"
        assert schedule.penalty_applied > 0

    def test_does_not_flag_future_repayments(self, db, active_loan):
        """Nightly task does NOT touch repayments with future due dates."""
        from apps.loans.models import RepaymentSchedule
        from apps.loans.tasks import run_nightly_overdue_and_penalty_check
        from django.utils import timezone

        schedule = RepaymentSchedule.objects.create(
            loan=active_loan,
            due_date=timezone.now().date() + timezone.timedelta(days=30),
            principal=Decimal("3000.00"),
            interest=Decimal("37.50"),
            total_due=Decimal("3037.50"),
            status="pending",
        )
        run_nightly_overdue_and_penalty_check()
        schedule.refresh_from_db()
        assert schedule.status == "pending"



# ── Analytics ─────────────────────────────────────────────────────────────────

class TestAnalytics:
    def test_executive_metrics_officer_access(self, officer_client):
        """Loan officer can access executive metrics."""
        response = officer_client.get("/api/loans/analytics/executive-metrics/")
        assert response.status_code == 200
        assert "total_outstanding_portfolio_principal" in response.data["data"]
        assert "par_30_pct" in response.data["data"]
        assert "collection_rate_pct" in response.data["data"]

    def test_executive_metrics_borrower_denied(self, auth_client):
        """Regular borrowers cannot access executive metrics."""
        response = auth_client.get("/api/loans/analytics/executive-metrics/")
        assert response.status_code == 403

    def test_csv_export_officer_access(self, officer_client):
        """Loan officer can download the CSV export."""
        response = officer_client.get("/api/loans/analytics/export-csv/")
        assert response.status_code == 200
        assert response["Content-Type"] == "text/csv"
