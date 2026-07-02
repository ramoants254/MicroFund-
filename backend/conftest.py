import pytest
from django.contrib.auth import get_user_model

User = get_user_model()


@pytest.fixture
def borrower(db):
    return User.objects.create_user(
        phone="+254700000001",
        password="testpass123",
        role="borrower",
        kyc_status="verified",
        is_phone_verified=True,
    )


@pytest.fixture
def borrower2(db):
    return User.objects.create_user(
        phone="+254700000002",
        password="testpass123",
        role="borrower",
        kyc_status="verified",
        is_phone_verified=True,
    )


@pytest.fixture
def borrower3(db):
    return User.objects.create_user(
        phone="+254700000003",
        password="testpass123",
        role="borrower",
        kyc_status="verified",
        is_phone_verified=True,
    )


@pytest.fixture
def loan_officer(db):
    return User.objects.create_user(
        phone="+254700000010",
        password="testpass123",
        role="loan_officer",
        kyc_status="verified",
        is_phone_verified=True,
    )


@pytest.fixture
def admin_user(db):
    return User.objects.create_user(
        phone="+254700000099",
        password="testpass123",
        role="admin",
        kyc_status="verified",
        is_phone_verified=True,
        is_staff=True,
    )


@pytest.fixture
def loan_product(db):
    from apps.loans.models import LoanProduct

    return LoanProduct.objects.create(
        name="Test Product",
        min_amount="1000.00",
        max_amount="50000.00",
        interest_rate="15.00",
        max_term_months=12,
        processing_fee_pct="1.00",
        is_active=True,
    )


@pytest.fixture
def approved_loan(db, borrower, loan_product):
    from apps.loans.models import Loan

    loan = Loan.objects.create(
        borrower=borrower,
        product=loan_product,
        amount="10000.00",
        term_months=3,
        interest_rate="15.00",
        status="approved",
    )
    return loan


@pytest.fixture
def active_loan(db, borrower, loan_product):
    from apps.loans.models import Loan

    loan = Loan.objects.create(
        borrower=borrower,
        product=loan_product,
        amount="10000.00",
        term_months=3,
        interest_rate="15.00",
        status="active",
    )
    return loan
