# EGMA Order Management

EGMA is an admin-only Order Management application and SDET QA automation framework built with **FastAPI**, **PostgreSQL**, **Vanilla HTML/CSS/JavaScript**, **Playwright + Pytest-BDD**, **Docker**, **Kubernetes**, and **GitHub Actions CI/CD**.

## Features

### Application
- **Two-screen web app (`application/`):**
  - **Admin Login (`login.html`):** Split-panel UI with password visibility toggles, Caps Lock warning, Remember Username (`localStorage`), and inline **Forgot Password / Reset Password** views.
  - **Order Dashboard (`index.html`):** Live summary cards, debounced/validated Order ID search, lens type & status filters, column sorting, pagination (`10` / `20` / `50` rows), order creation, order editing, status updates with audit history, and logout.
- **FastAPI Backend (`backend/app/`):**
  - Argon2 password hashing (`pwdlib`), HTTP-only `egma_session` cookies, and `X-CSRF-Token` protection on state-changing routes.
  - Expiring single-use hashed password reset tokens (`password_reset_tokens`) with delivery via **Meta WhatsApp Cloud API** (`whatsapp.py`), optional **SMTP**, or backend terminal logs in local development.
  - PostgreSQL persistence via SQLAlchemy 2.0, `psycopg` v3, and Alembic migrations (`0001`–`0003`).
  - Liveness (`/health/live`) and database readiness (`/health/ready`) endpoints.

### QA Automation Framework (`test/`)
- **BDD & Page Object Model:** Gherkin scenarios for login/recovery ([login.feature](test/features/login.feature)) and dashboard workflows ([egma_dashboard.feature](test/features/egma_dashboard.feature)) backed by [egma_login_page.py](test/pages/egma_login_page.py) and [egma_dashboard_page.py](test/pages/egma_dashboard_page.py).
- **Single-login session reuse:** `egma_auth_state` logs in once per session and shares Playwright `storage_state` across isolated `authenticated_page` test contexts.
- **Failure diagnostics:** Automatic full-page screenshots (`test/screenshots/`), Playwright traces (`test/traces/`), and optional `pytest-html` reports (`test/reports/`).
- **API & Security Suites:** Auth, CSRF, forged-token rejection, WhatsApp Cloud API unit/integration checks, and Orders boundary tests ([test_egma_auth_api.py](test/api_tests/test_egma_auth_api.py), [test_egma_orders_api.py](test/api_tests/test_egma_orders_api.py), [test_whatsapp_cloud_api.py](test/api_tests/test_whatsapp_cloud_api.py)).

---

## Local Development Setup

### Requirements
- Python 3.11+
- PostgreSQL 17+ (local service or Docker)
- Playwright Chromium (`playwright install chromium`) for UI tests

### 1. Configure Environment
Copy `.env.example` to `.env` and fill in your local PostgreSQL and test values. Keep `.env` private (it is ignored by Git).

```bash
cp .env.example .env
```

*(If `DATABASE_URL` contains reserved characters like `@`, URL-encode them, e.g. `%40`.)*

### 2. Install Python Dependencies & Migrate Database
```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
playwright install chromium

sudo service postgresql start
set -a && source .env && set +a
cd backend
alembic upgrade head
```

### 3. Create an Admin & Seed Sample Orders
```bash
python -m app.create_admin
python -m app.seed_data --count 500
```

To link or update a WhatsApp number (E.164 format) on an existing admin:
```bash
python -m app.set_admin_whatsapp --username <admin-username> --whatsapp +91<number>
```

### 4. Start Backend & Frontend
**Terminal 1 (Backend on port `8000`):**
```bash
source venv/bin/activate
set -a && source .env && set +a
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 (Frontend on port `3000`):**
```bash
python3 -m http.server 3000 --directory application
```

Open **http://localhost:3000** (API docs: **http://localhost:8000/docs**).

---

## Running Automated Tests

Ensure PostgreSQL, the backend (`8000`), and the frontend (`3000`) are running, with `EGMA_ADMIN_USERNAME` and `EGMA_ADMIN_PASSWORD` set in `.env`:

```bash
source venv/bin/activate
set -a && source .env && set +a

# Full EGMA API + unit suite
pytest test/api_tests/test_egma_auth_api.py test/api_tests/test_egma_orders_api.py test/api_tests/test_whatsapp_cloud_api.py

# Full UI suite (visible Chromium by default; use PLAYWRIGHT_HEADLESS=true for CI/headless)
pytest -m ui --html=test/reports/ui_report.html --self-contained-html

# Full deterministic EGMA regression suite (API + UI, excluding external JSONPlaceholder practice tests)
PLAYWRIGHT_HEADLESS=true pytest -m regression --html=test/reports/egma_regression.html --self-contained-html
```

---

## Docker & Docker Compose

Run the full containerized stack (`database`, `migrate`, `backend`, `frontend` Nginx reverse-proxy on port `3000`):

```bash
set -a && source .env && set +a
docker compose up -d --build
```

Create an admin and seed orders inside the running backend container:
```bash
docker compose exec backend python -m app.create_admin
docker compose exec backend python -m app.seed_data --count 500
```

---

## Kubernetes & CI/CD

- **Kubernetes manifests:** Located in [k8s/](k8s/) (plus [k8s-local/](k8s-local/) for local `kind` image overrides). See [k8s/README.md](k8s/README.md) for secret creation, deployment, `port-forward`, and PostgreSQL `pg_dump`/`pg_restore` backup steps.
- **GitHub Actions CI/CD:** [.github/workflows/ci-cd.yml](.github/workflows/ci-cd.yml) runs syntax & unit checks, spins up PostgreSQL to run the full `regression` suite, builds & pushes `ghcr.io/shre99/project-egma-backend` and `ghcr.io/shre99/project-egma-frontend`, and deploys to Kubernetes when `KUBECONFIG` is configured in repository secrets.

---

## Local Database Backup

```bash
set -a && source .env && set +a
mkdir -p backups
pg_dump -h 127.0.0.1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -W > "backups/egma-$(date +%F-%H%M).dump"
```
