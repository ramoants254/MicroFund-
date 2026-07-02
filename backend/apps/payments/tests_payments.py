"""
Tests for the payments app:
- STK Push repayment initiation
- M-Pesa STK callback processing (success + failure)
- M-Pesa B2C callback processing (success + failure)
- Payment ledger allocation service
- Idempotency of callback processing
"""
import pytest
from decimal import Decimal
from unittest.mock import patch, MagicMock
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


# ── Payment Ledger Allocation ─────────────────────────────────────────────────

class TestAllocateRepaymentLedger:
    def test_full_payment_closes_single_installment(self, db, active_loan):
        """Exact payment amount marks the installment as paid."""
        from apps.loans.models import RepaymentSchedule
        from apps.payments.services import allocate_repayment_ledger
        from django.utils import timezone

        RepaymentSchedule.objects.filter(loan=active_loan).delete()

        schedule = RepaymentSchedule.objects.create(
            loan=active_loan,
            due_date=timezone.now().date(),
            principal=Decimal("3000.00"),
            interest=Decimal("37.50"),
            total_due=Decimal("3037.50"),
            status="pending",
        )

        surplus = allocate_repayment_ledger(active_loan, Decimal("3037.50"))
        schedule.refresh_from_db()

        assert schedule.status == "paid"
        assert schedule.paid_amount == Decimal("3037.50")
        assert surplus == Decimal("0.00")

    def test_partial_payment_leaves_installment_pending(self, db, active_loan):
        """Partial payment increments paid_amount but keeps status pending."""
        from apps.loans.models import RepaymentSchedule
        from apps.payments.services import allocate_repayment_ledger
        from django.utils import timezone

        RepaymentSchedule.objects.filter(loan=active_loan).delete()

        schedule = RepaymentSchedule.objects.create(
            loan=active_loan,
            due_date=timezone.now().date(),
            principal=Decimal("3000.00"),
            interest=Decimal("37.50"),
            total_due=Decimal("3037.50"),
            status="pending",
        )

        surplus = allocate_repayment_ledger(active_loan, Decimal("1000.00"))
        schedule.refresh_from_db()

        assert schedule.status == "pending"
        assert schedule.paid_amount == Decimal("1000.00")
        assert surplus == Decimal("0.00")

    def test_overpayment_covers_multiple_installments(self, db, active_loan):
        """A surplus payment automatically covers the next installment."""
        from apps.loans.models import RepaymentSchedule
        from apps.payments.services import allocate_repayment_ledger
        from django.utils import timezone

        RepaymentSchedule.objects.filter(loan=active_loan).delete()

        s1 = RepaymentSchedule.objects.create(
            loan=active_loan,
            due_date=timezone.now().date(),
            principal=Decimal("2000.00"),
            interest=Decimal("25.00"),
            total_due=Decimal("2025.00"),
            status="pending",
        )
        s2 = RepaymentSchedule.objects.create(
            loan=active_loan,
            due_date=timezone.now().date() + timezone.timedelta(days=30),
            principal=Decimal("2000.00"),
            interest=Decimal("25.00"),
            total_due=Decimal("2025.00"),
            status="pending",
        )

        surplus = allocate_repayment_ledger(active_loan, Decimal("4050.00"))
        s1.refresh_from_db()
        s2.refresh_from_db()

        assert s1.status == "paid"
        assert s2.status == "paid"

    def test_all_paid_closes_loan(self, db, active_loan):
        """When all installments are paid, the loan status becomes closed."""
        from apps.loans.models import RepaymentSchedule
        from apps.payments.services import allocate_repayment_ledger
        from django.utils import timezone

        RepaymentSchedule.objects.filter(loan=active_loan).delete()

        schedule = RepaymentSchedule.objects.create(
            loan=active_loan,
            due_date=timezone.now().date(),
            principal=Decimal("10000.00"),
            interest=Decimal("125.00"),
            total_due=Decimal("10125.00"),
            status="pending",
        )

        allocate_repayment_ledger(active_loan, Decimal("10125.00"))
        active_loan.refresh_from_db()
        assert active_loan.status == "closed"
        assert active_loan.closed_at is not None


# ── STK Push Initiation ───────────────────────────────────────────────────────

class TestInitiateRepayment:
    @patch("apps.payments.views.MpesaClient")
    def test_initiate_stk_push_success(self, mock_mpesa_class, auth_client, active_loan):
        """Borrower initiates an STK push and a pending payment is created."""
        mock_instance = MagicMock()
        mock_mpesa_class.return_value = mock_instance
        mock_instance.initiate_stk_push.return_value = {
            "ResponseCode": "0",
            "CheckoutRequestID": "ws_CO_TEST12345",
            "MerchantRequestID": "MERCH-MOCK-01",
        }

        response = auth_client.post(
            "/api/payments/initiate-repayment/",
            {"loan_id": str(active_loan.id), "amount": "3000.00"},
            format="json",
        )

        assert response.status_code == 200
        assert response.data["status"] == "success"

        from apps.payments.models import Payment
        payment = Payment.objects.get(checkout_request_id="ws_CO_TEST12345")
        assert payment.status == "pending"
        assert payment.direction == "inbound"

    @patch("apps.payments.views.MpesaClient")
    def test_initiate_stk_push_gateway_error(self, mock_mpesa_class, auth_client, active_loan):
        """When Safaricom returns an error, the view returns 502."""
        mock_instance = MagicMock()
        mock_mpesa_class.return_value = mock_instance
        mock_instance.initiate_stk_push.side_effect = Exception("Gateway timeout")

        response = auth_client.post(
            "/api/payments/initiate-repayment/",
            {"loan_id": str(active_loan.id), "amount": "3000.00"},
            format="json",
        )

        assert response.status_code == 502


# ── STK Callback Processing ───────────────────────────────────────────────────

class TestMpesaSTKCallback:
    def _create_pending_payment(self, loan, checkout_id):
        from apps.payments.models import Payment
        return Payment.objects.create(
            loan=loan,
            user=loan.borrower,
            amount=Decimal("3000.00"),
            direction="inbound",
            status="pending",
            phone=loan.borrower.phone,
            checkout_request_id=checkout_id,
        )

    def test_stk_callback_success_marks_payment_completed(self, api_client, db, active_loan):
        """A successful STK callback marks the payment as completed."""
        from apps.loans.models import RepaymentSchedule
        from django.utils import timezone

        RepaymentSchedule.objects.filter(loan=active_loan).delete()

        RepaymentSchedule.objects.create(
            loan=active_loan,
            due_date=timezone.now().date(),
            principal=Decimal("3000.00"),
            interest=Decimal("37.50"),
            total_due=Decimal("3037.50"),
            status="pending",
        )

        payment = self._create_pending_payment(active_loan, "ws_CO_STK001")

        payload = {
            "Body": {
                "stkCallback": {
                    "CheckoutRequestID": "ws_CO_STK001",
                    "ResultCode": 0,
                    "ResultDesc": "The service request is processed successfully.",
                    "CallbackMetadata": {
                        "Item": [
                            {"Name": "MpesaReceiptNumber", "Value": "RCT123456"},
                            {"Name": "Amount", "Value": 3000},
                        ]
                    },
                }
            }
        }
        response = api_client.post(
            "/api/payments/mpesa/callback/", payload, format="json"
        )

        assert response.status_code == 200
        assert response.data["ResultCode"] == 0
        payment.refresh_from_db()
        assert payment.status == "completed"
        assert payment.mpesa_receipt == "RCT123456"

    def test_stk_callback_failure_marks_payment_failed(self, api_client, db, active_loan):
        """A failed STK callback (user cancelled) marks payment as failed."""
        payment = self._create_pending_payment(active_loan, "ws_CO_STK002")

        payload = {
            "Body": {
                "stkCallback": {
                    "CheckoutRequestID": "ws_CO_STK002",
                    "ResultCode": 1032,
                    "ResultDesc": "Request cancelled by user.",
                }
            }
        }
        response = api_client.post(
            "/api/payments/mpesa/callback/", payload, format="json"
        )

        payment.refresh_from_db()
        assert payment.status == "failed"
        assert "cancelled" in payment.failure_reason

    def test_stk_callback_idempotent_on_duplicate(self, api_client, db, active_loan):
        """Duplicate STK callbacks with same receipt are handled idempotently."""
        from apps.payments.models import Payment
        # First create an already-completed payment with the same receipt
        Payment.objects.create(
            loan=active_loan,
            user=active_loan.borrower,
            amount=Decimal("3000.00"),
            direction="inbound",
            status="completed",
            phone=active_loan.borrower.phone,
            checkout_request_id="ws_CO_STK003",
            mpesa_receipt="DUPL_RCT_001",
        )
        # Create second pending payment (same receipt will be in callback)
        self._create_pending_payment(active_loan, "ws_CO_STK004")

        payload = {
            "Body": {
                "stkCallback": {
                    "CheckoutRequestID": "ws_CO_STK004",
                    "ResultCode": 0,
                    "ResultDesc": "Success",
                    "CallbackMetadata": {
                        "Item": [{"Name": "MpesaReceiptNumber", "Value": "DUPL_RCT_001"}]
                    },
                }
            }
        }
        # This should not raise and should return 200 (idempotent)
        response = api_client.post(
            "/api/payments/mpesa/callback/", payload, format="json"
        )
        assert response.data["ResultCode"] == 0

    def test_stk_callback_unknown_checkout_id(self, api_client, db):
        """Callback with unknown CheckoutRequestID returns ResultCode 1."""
        payload = {
            "Body": {
                "stkCallback": {
                    "CheckoutRequestID": "ws_CO_UNKNOWN",
                    "ResultCode": 0,
                    "ResultDesc": "Success",
                    "CallbackMetadata": {"Item": []},
                }
            }
        }
        response = api_client.post(
            "/api/payments/mpesa/callback/", payload, format="json"
        )
        assert response.data["ResultCode"] == 1


# ── B2C Callback Processing ───────────────────────────────────────────────────

class TestMpesaB2CCallback:
    def _create_pending_disbursement(self, loan, originator_id):
        from apps.payments.models import Payment
        return Payment.objects.create(
            loan=loan,
            user=loan.borrower,
            amount=loan.amount,
            direction="outbound",
            status="pending",
            phone=loan.borrower.phone,
            checkout_request_id=originator_id,
        )

    def test_b2c_callback_success_activates_loan(self, api_client, db, approved_loan):
        """Successful B2C callback marks payment complete and activates the loan."""
        payment = self._create_pending_disbursement(approved_loan, "B2C-ORIG-001")

        payload = {
            "Result": {
                "OriginatorConversationID": "B2C-ORIG-001",
                "ResultCode": 0,
                "ResultDesc": "The service request is processed successfully.",
                "TransactionID": "DISBURSE_TXN_001",
            }
        }
        response = api_client.post(
            "/api/payments/mpesa/callback/", payload, format="json"
        )

        assert response.status_code == 200
        assert response.data["ResultCode"] == 0

        payment.refresh_from_db()
        assert payment.status == "completed"
        assert payment.mpesa_receipt == "DISBURSE_TXN_001"

        approved_loan.refresh_from_db()
        assert approved_loan.status == "active"
        assert approved_loan.disbursed_at is not None

    def test_b2c_callback_failure_marks_payment_failed(self, api_client, db, approved_loan):
        """Failed B2C callback marks the payment as failed."""
        payment = self._create_pending_disbursement(approved_loan, "B2C-ORIG-002")

        payload = {
            "Result": {
                "OriginatorConversationID": "B2C-ORIG-002",
                "ResultCode": 2001,
                "ResultDesc": "The initiator information is invalid.",
                "TransactionID": None,
            }
        }
        api_client.post("/api/payments/mpesa/callback/", payload, format="json")

        payment.refresh_from_db()
        assert payment.status == "failed"

    def test_b2c_callback_idempotent(self, api_client, db, approved_loan):
        """A second B2C success callback for an already-completed payment is ignored."""
        from apps.payments.models import Payment
        Payment.objects.create(
            loan=approved_loan,
            user=approved_loan.borrower,
            amount=approved_loan.amount,
            direction="outbound",
            status="completed",
            phone=approved_loan.borrower.phone,
            checkout_request_id="B2C-ORIG-003",
            mpesa_receipt="DISBURSE_TXN_003",
        )

        payload = {
            "Result": {
                "OriginatorConversationID": "B2C-ORIG-003",
                "ResultCode": 0,
                "ResultDesc": "Success",
                "TransactionID": "DISBURSE_TXN_003",
            }
        }
        response = api_client.post(
            "/api/payments/mpesa/callback/", payload, format="json"
        )
        assert response.data["ResultCode"] == 0

    def test_b2c_callback_invalid_payload_returns_error(self, api_client, db):
        """Completely unrecognised payload schema returns ResultCode 1."""
        response = api_client.post(
            "/api/payments/mpesa/callback/", {"garbage": "data"}, format="json"
        )
        assert response.data["ResultCode"] == 1
