# 🏦 MicroFund

A full-stack microfinance platform built for the Kenyan market. MicroFund enables group-based (Grameen-model) and individual loan origination, underwriting, disbursement via M-Pesa B2C, and real-time repayment collection via M-Pesa STK Push — all orchestrated through a containerised, production-grade architecture.

---

## 📐 Architecture Overview

```
Internet → Nginx (port 80)
            ├── /          → Next.js Frontend  (port 3000)
            └── /api/      → Django REST API   (port 8000)
                                ├── Celery Worker (async tasks)
                                ├── Celery Beat  (scheduled jobs)
                                ├── PostgreSQL   (primary DB)
                                └── Redis        (broker + cache)
```

| Layer           | Technology                                  |
|-----------------|---------------------------------------------|
| Frontend        | Next.js 15, TypeScript, TailwindCSS, Recharts |
| Backend API     | Django 5.0, Django REST Framework 3.15      |
| Auth            | JWT (SimpleJWT) + Phone OTP via Africa's Talking |
| Async Tasks     | Celery 5 + Django Celery Beat               |
| Database        | PostgreSQL 16                               |
| Cache / Broker  | Redis 7                                     |
| Payments        | Safaricom Daraja (STK Push + B2C)           |
| Notifications   | Africa's Talking SMS + SendGrid Email       |
| Reverse Proxy   | Nginx 1.25                                  |
| Containers      | Docker Compose (dev), Docker (prod-ready)   |

---

## ✨ Feature Set

### 👤 Users & Authentication
- Phone-number based registration with 6-digit OTP verification via SMS
- JWT access tokens (15 min) + rotating refresh tokens (7 days) with blacklisting
- User roles: `borrower`, `guarantor`, `loan_officer`, `admin`
- KYC status tracking (`pending` → `verified` → `rejected`)
- Dynamic credit scoring engine (300–850 range) based on repayment history, KYC completeness, and account longevity

### 💰 Loan Management
- Configurable `LoanProduct` catalog (amount limits, interest rates, term caps)
- Reducing-balance amortization schedule generation
- Full loan lifecycle: `draft` → `submitted` → `approved` → `active` → `closed`
- Loan officer / admin underwriting queue with approve/reject actions
- Live amortization calculator (both API and client-side preview in the UI)
- CSV portfolio export for active and overdue loans

### 👥 Group Lending (Grameen Model)
- Create lending circles (up to 15 active members)
- KYC-gated invitations and membership acceptance
- Mutual solidarity enforcement — a group is suspended if any member has overdue repayments
- Group loan proposals require 60% membership approval via in-app voting
- Guarantor co-sign endorsement flow for high-value loans (>KES 50,000)

### 📱 M-Pesa Integration (Safaricom Daraja)
- **Inbound STK Push** — borrowers repay loans directly from their phones
- **Outbound B2C** — loan disbursements sent directly to borrower M-Pesa wallets upon approval
- Idempotent webhook callback handlers for both STK and B2C confirmation payloads
- Sandbox mock mode (no real API credentials required for local dev)

### 📊 Analytics & Reporting
- Executive KPI dashboard: Active Portfolio Principal, PAR-30, PAR-90, Collection Rate
- Recharts visualisations (bar chart + donut gauge)
- CSV export of active portfolio

### ⏱️ Automated Background Jobs (Celery)
| Task | Schedule |
|------|---------|
| Nightly overdue detection + 5% penalty accrual | Daily |
| 3-day repayment SMS reminders | Daily |
| Solidarity group sweep (auto-suspend on defaults) | Daily |
| Credit score recalculation | On loan application |
| B2C disbursement | On loan approval |

---

## 🚀 Getting Started

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) ≥ 24
- [Docker Compose](https://docs.docker.com/compose/) ≥ 2
- (Optional) Make

### 1. Clone the Repository

```bash
git clone <repository-url>
cd microfund
```

### 2. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` and fill in the required values. For local development, the defaults will work with the sandbox M-Pesa credentials already provided.

Key variables:

| Variable | Description |
|----------|-------------|
| `SECRET_KEY` | Django secret key (generate a random 50+ char string) |
| `POSTGRES_PASSWORD` | PostgreSQL password |
| `REDIS_PASSWORD` | Redis password |
| `NEXTAUTH_SECRET` | NextAuth secret key |
| `MPESA_CONSUMER_KEY` | Safaricom Daraja consumer key |
| `MPESA_CONSUMER_SECRET` | Safaricom Daraja consumer secret |
| `AT_API_KEY` | Africa's Talking API key (for SMS) |
| `SENDGRID_API_KEY` | SendGrid API key (for email) |

> **Note:** In sandbox mode (default), all M-Pesa and SMS calls are mocked locally — no real credentials are needed.

### 3. Start the Stack

```bash
make up
# or: docker compose up -d
```

All 7 services will start: `postgres`, `redis`, `backend`, `celery-worker`, `celery-beat`, `frontend`, `nginx`.

### 4. Apply Database Migrations

```bash
make migrate
# or: docker compose exec backend python manage.py migrate
```

### 5. Seed Loan Products

```bash
make seed
# or: docker compose exec backend python manage.py loaddata fixtures/dev_seed.json
```

This loads 3 starter loan products:
- **Salary Advance Loan** — KES 1,000–50,000 @ 15% p.a., up to 3 months
- **Chama Business Expansion Loan** — KES 10,000–150,000 @ 12% p.a., up to 6 months
- **Small Business Enterprise Loan** — KES 50,000–500,000 @ 10% p.a., up to 12 months

### 6. Create a Superuser (Admin)

```bash
make createsuperuser
# or: docker compose exec backend python manage.py createsuperuser
```

### 7. Access the Application

| Service | URL |
|---------|-----|
| Frontend | http://localhost |
| Django Admin | http://localhost/admin/ |
| Swagger UI | http://localhost/api/schema/swagger-ui/ |
| ReDoc | http://localhost/api/schema/redoc/ |
| Backend API (direct) | http://localhost:8000/api/ |

---

## 🔌 API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/auth/register/` | Register a new user |
| `POST` | `/api/auth/verify-otp/` | Verify phone OTP |
| `POST` | `/api/auth/login/` | Obtain JWT tokens |
| `POST` | `/api/auth/token/refresh/` | Refresh access token |
| `POST` | `/api/auth/logout/` | Blacklist refresh token |
| `GET/PATCH` | `/api/users/me/` | Get/update user profile |

### Loans
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/loans/products/` | List active loan products |
| `POST` | `/api/loans/calculator/` | Simulate amortization schedule |
| `GET/POST` | `/api/loans/applications/` | List/create loan applications |
| `GET` | `/api/loans/applications/{id}/` | Get loan detail + repayment schedule |
| `POST` | `/api/loans/applications/{id}/approve/` | Approve loan (officer/admin) |
| `POST` | `/api/loans/applications/{id}/reject/` | Reject loan (officer/admin) |
| `GET` | `/api/loans/analytics/executive-metrics/` | Portfolio KPIs (officer/admin) |
| `GET` | `/api/loans/analytics/export-csv/` | Download portfolio CSV (officer/admin) |

### Payments
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/payments/initiate-repayment/` | Trigger M-Pesa STK Push repayment |
| `POST` | `/api/payments/mpesa/callback/` | Safaricom webhook callback receiver |
| `GET` | `/api/payments/history/` | List user payment history |

### Groups
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET/POST` | `/api/groups/` | List/create lending groups |
| `POST` | `/api/groups/{id}/invite/` | Invite a member by phone |
| `POST` | `/api/groups/{id}/accept-invite/` | Accept group invitation |
| `GET/POST` | `/api/group-loans/` | List/create group loan proposals |
| `POST` | `/api/group-loans/{id}/vote/` | Cast approval vote on group loan |
| `GET/POST` | `/api/guarantors/` | Manage guarantor requests |
| `POST` | `/api/guarantors/{id}/respond/` | Accept/decline co-sign endorsement |

---

## 🛠️ Developer Commands (Makefile)

```bash
make up               # Start all containers (detached)
make down             # Stop all containers
make build            # Rebuild all images
make logs             # Follow logs from all services
make migrate          # Run Django database migrations
make makemigrations   # Generate new migration files
make seed             # Load dev seed fixtures
make createsuperuser  # Create a Django superuser
make shell-be         # Open Django shell
make shell-db         # Connect to PostgreSQL
make test             # Run pytest test suite with coverage
make test-be          # Alias for make test
make lint             # Run black + isort lint checks
```

---

## 🧪 Testing

The test runner is configured with `pytest-django` and `pytest-cov`.

```bash
# Run all tests with coverage report
make test

# Or directly:
docker compose exec backend pytest --cov=. --cov-report=term-missing
```

---

## 📱 M-Pesa Integration Notes

MicroFund integrates with the **Safaricom Daraja API** for two payment flows:

### STK Push (Inbound Repayments)
1. Borrower submits repayment amount via the UI.
2. Backend calls `stkpush/v1/processrequest`.
3. A `pending` Payment record is created.
4. Safaricom delivers a callback to `/api/payments/mpesa/callback/`.
5. On success, the payment is marked `completed` and applied to the repayment schedule ledger.
6. If all installments are paid, the loan closes automatically.

### B2C (Outbound Disbursements)
1. Loan officer approves a loan in the underwriting dashboard.
2. Backend saves the loan as `approved` and dispatches the `disburse_loan_task` Celery task.
3. The task calls `mpesa/b2c/v1/paymentrequest`.
4. A `pending` outbound Payment record is created.
5. Safaricom delivers a `Result` callback to `/api/payments/mpesa/callback/`.
6. On success, the payment is marked `completed` and the loan transitions to `active`.

> **Sandbox mode:** If `MPESA_CONSUMER_KEY` is set to `placeholder_key`, all API calls return mocked responses. No real funds are moved.

---

## 🔔 Notification System

Notifications are dispatched asynchronously via Celery:

- **SMS** — Africa's Talking (falls back to mock `print` in sandbox)
- **Email** — SendGrid SMTP (falls back to mock `print` in sandbox)

Event types triggered automatically:
- `repayment_reminder_3_day` — 3-day advance repayment SMS reminders
- OTP verification SMS on registration

---

## 🏗️ Project Structure

```
microfund/
├── backend/
│   ├── apps/
│   │   ├── users/          # Auth, OTP, user profiles, credit scoring
│   │   ├── loans/          # Products, applications, schedules, analytics
│   │   ├── payments/       # M-Pesa STK + B2C, payment ledger
│   │   ├── groups/         # Lending circles, voting, guarantors
│   │   └── notifications/  # SMS + email dispatch, retry logic
│   ├── core/
│   │   ├── settings/
│   │   │   ├── base.py     # Shared settings
│   │   │   └── dev.py      # Dev environment overrides
│   │   ├── celery.py       # Celery app configuration
│   │   └── urls.py         # Root URL configuration
│   ├── fixtures/
│   │   └── dev_seed.json   # Starter loan products
│   ├── requirements/
│   │   ├── base.txt        # Production dependencies
│   │   └── dev.txt         # Dev dependencies (pytest, black, isort)
│   └── Dockerfile.dev
├── frontend/
│   └── src/
│       ├── app/
│       │   ├── (dashboard)/
│       │   │   ├── loans/  # Borrower loan workspace
│       │   │   └── groups/ # Group lending center
│       │   ├── admin-dashboard/  # Underwriter command room
│       │   ├── login/      # Login page
│       │   ├── register/   # Registration page
│       │   └── verify-otp/ # OTP verification page
│       ├── lib/
│       │   ├── api/client.ts    # Authenticated API client
│       │   └── auth/            # NextAuth configuration
│       └── middleware.ts        # Route protection middleware
├── nginx/
│   └── nginx.dev.conf      # Reverse proxy configuration
├── docker-compose.yml
├── Makefile
└── .env.example
```

---

## 🔐 Security Notes

- JWT tokens are short-lived (15 min access) with rotating refresh tokens
- Refresh tokens are blacklisted on logout
- OTP codes expire after 10 minutes
- M-Pesa callback endpoint is CSRF-exempt (required by Safaricom)
- KYC verification is required before joining groups or creating loans
- For production, set `DEBUG=False`, configure `SECURE_HSTS_SECONDS`, `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, and `CSRF_COOKIE_SECURE`

---

## 📄 License

This project is proprietary. All rights reserved.
