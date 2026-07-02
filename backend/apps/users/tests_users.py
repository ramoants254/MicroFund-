"""
Tests for the users app:
- Registration
- OTP verification
- Login / JWT tokens
- Profile retrieval and update
- Credit score calculation task
"""
import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient
from unittest.mock import patch

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def auth_client(api_client, borrower):
    """API client authenticated as a borrower."""
    response = api_client.post(
        "/api/auth/login/",
        {"phone": borrower.phone, "password": "testpass123"},
        format="json",
    )
    token = response.data["data"]["access"]
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return api_client


@pytest.fixture
def officer_client(api_client, loan_officer):
    response = api_client.post(
        "/api/auth/login/",
        {"phone": loan_officer.phone, "password": "testpass123"},
        format="json",
    )
    token = response.data["data"]["access"]
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return api_client


# ── Registration ──────────────────────────────────────────────────────────────

class TestRegistration:
    @patch("apps.users.views.send_otp_sms")
    def test_register_success(self, mock_otp, api_client, db):
        """Successful registration returns 201 and user data."""
        mock_otp.return_value = {"status": "mocked", "otp": "123456"}
        response = api_client.post(
            "/api/auth/register/",
            {"phone": "+254711111111", "password": "strongpass99"},
            format="json",
        )
        assert response.status_code == 201
        assert response.data["status"] == "success"
        assert User.objects.filter(phone="+254711111111").exists()
        mock_otp.assert_called_once()

    @patch("apps.users.views.send_otp_sms")
    def test_register_duplicate_phone(self, mock_otp, api_client, borrower):
        """Duplicate phone number returns 400."""
        mock_otp.return_value = {"status": "mocked"}
        response = api_client.post(
            "/api/auth/register/",
            {"phone": borrower.phone, "password": "strongpass99"},
            format="json",
        )
        assert response.status_code == 400
        assert response.data["status"] == "error"

    @patch("apps.users.views.send_otp_sms")
    def test_register_weak_password(self, mock_otp, api_client, db):
        """Short password fails validation."""
        mock_otp.return_value = {"status": "mocked"}
        response = api_client.post(
            "/api/auth/register/",
            {"phone": "+254722222222", "password": "short"},
            format="json",
        )
        assert response.status_code == 400


# ── OTP Verification ─────────────────────────────────────────────────────────

class TestOTPVerification:
    def test_verify_otp_success(self, api_client, db):
        """Valid OTP marks phone as verified and returns tokens."""
        user = User.objects.create_user(
            phone="+254733333333", password="testpass123"
        )
        user.otp_code = "654321"
        from django.utils import timezone
        user.otp_created_at = timezone.now()
        user.save()

        response = api_client.post(
            "/api/auth/verify-otp/",
            {"phone": "+254733333333", "otp": "654321"},
            format="json",
        )
        assert response.status_code == 200
        assert response.data["status"] == "success"
        assert "access" in response.data["data"]
        user.refresh_from_db()
        assert user.is_phone_verified is True
        assert user.otp_code is None

    def test_verify_otp_wrong_code(self, api_client, db):
        """Wrong OTP returns 400."""
        user = User.objects.create_user(phone="+254744444444", password="testpass123")
        from django.utils import timezone
        user.otp_code = "111111"
        user.otp_created_at = timezone.now()
        user.save()

        response = api_client.post(
            "/api/auth/verify-otp/",
            {"phone": "+254744444444", "otp": "999999"},
            format="json",
        )
        assert response.status_code == 400

    def test_verify_otp_expired(self, api_client, db):
        """Expired OTP (>10 min) returns 400."""
        user = User.objects.create_user(phone="+254755555555", password="testpass123")
        from django.utils import timezone
        user.otp_code = "777777"
        user.otp_created_at = timezone.now() - timezone.timedelta(minutes=15)
        user.save()

        response = api_client.post(
            "/api/auth/verify-otp/",
            {"phone": "+254755555555", "otp": "777777"},
            format="json",
        )
        assert response.status_code == 400

    def test_verify_otp_user_not_found(self, api_client, db):
        """Unknown phone returns 404."""
        response = api_client.post(
            "/api/auth/verify-otp/",
            {"phone": "+254799999999", "otp": "123456"},
            format="json",
        )
        assert response.status_code == 404


# ── Login ─────────────────────────────────────────────────────────────────────

class TestLogin:
    def test_login_success(self, api_client, borrower):
        """Valid credentials return JWT tokens and user info."""
        response = api_client.post(
            "/api/auth/login/",
            {"phone": borrower.phone, "password": "testpass123"},
            format="json",
        )
        assert response.status_code == 200
        assert response.data["status"] == "success"
        assert "access" in response.data["data"]
        assert "refresh" in response.data["data"]
        assert response.data["data"]["user"]["phone"] == borrower.phone

    def test_login_wrong_password(self, api_client, borrower):
        """Wrong password returns 401."""
        response = api_client.post(
            "/api/auth/login/",
            {"phone": borrower.phone, "password": "wrongpass"},
            format="json",
        )
        assert response.status_code == 401

    def test_login_unknown_phone(self, api_client, db):
        """Unknown phone returns 401."""
        response = api_client.post(
            "/api/auth/login/",
            {"phone": "+254700000000", "password": "testpass123"},
            format="json",
        )
        assert response.status_code == 401


# ── Profile ───────────────────────────────────────────────────────────────────

class TestUserProfile:
    def test_get_profile_authenticated(self, auth_client, borrower):
        """Authenticated user can fetch their own profile."""
        response = auth_client.get("/api/users/me/")
        assert response.status_code == 200
        assert response.data["data"]["phone"] == borrower.phone
        assert response.data["data"]["role"] == "borrower"

    def test_get_profile_unauthenticated(self, api_client):
        """Unauthenticated request returns 401."""
        response = api_client.get("/api/users/me/")
        assert response.status_code == 401

    def test_update_profile_email(self, auth_client, borrower):
        """Authenticated user can update their email."""
        response = auth_client.patch(
            "/api/users/me/",
            {"email": "newemail@example.com"},
            format="json",
        )
        assert response.status_code == 200
        borrower.refresh_from_db()
        assert borrower.email == "newemail@example.com"


# ── Credit Score Task ─────────────────────────────────────────────────────────

class TestCreditScoreTask:
    def test_base_score_new_user(self, db, borrower):
        """New user with verified KYC should score at least 400."""
        from apps.loans.tasks import calculate_credit_score_task
        score = calculate_credit_score_task(str(borrower.id))
        assert score >= 400

    def test_nonexistent_user_returns_floor(self, db):
        """Non-existent user ID returns the floor score of 300."""
        from apps.loans.tasks import calculate_credit_score_task
        score = calculate_credit_score_task("00000000-0000-0000-0000-000000000000")
        assert score == 300

    def test_score_reduced_by_defaults(self, db, borrower, loan_product):
        """User with defaulted loans gets a score penalty."""
        from apps.loans.models import Loan
        from apps.loans.tasks import calculate_credit_score_task
        Loan.objects.create(
            borrower=borrower,
            product=loan_product,
            amount="5000.00",
            term_months=3,
            interest_rate="15.00",
            status="defaulted",
        )
        score = calculate_credit_score_task(str(borrower.id))
        # Score should be lower than base verified KYC score (~400)
        assert score < 450
