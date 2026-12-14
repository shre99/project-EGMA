# EGMA Order Management Project Handoff

This document is a working handoff for another engineer or model continuing the EGMA learning project. Read [agents.md](agents.md) before changing code; it is the repository's engineering guidance and takes precedence over assumptions in this handoff.

## Project goal

Build a small admin-only EGMA Order Management application and a maintainable QA automation framework, then containerize and deploy the application with Kubernetes and CI/CD. This is a learning project. The expected dataset is currently around 1,000 records and should remain at or below 10,000.

The planned delivery order is:

1. Build and verify backend API and persistence.
2. Build the login and order dashboard frontend and connect it to the API.
3. Automate the user journeys, manually review the UI, and fix issues found.
4. Prepare Docker, Kubernetes and CI/CD deployment.

## Current architecture

### Frontend

- Static HTML/CSS/JavaScript under `application/`.
- `login.html` is the admin login screen.
- `index.html` is the protected order dashboard.
- `js/config.js` points local browser hosts to the API on port 8000; deployed configuration expects `/api` to be routed on the same origin.
- `js/api_client.js` centralizes fetch calls, credentials, CSRF header handling and API errors.
- `js/login.js` submits credentials and redirects after a successful login.
- `js/app.js` loads the current admin, summary counts and order rows; it also handles search, filters, sorting, pagination, order details/history, order creation, order edits, status updates and logout.
- `data/orders.js` is legacy/static sample data and is not the dashboard's source of truth after API integration.

For local UI viewing, serve `application/` with Python's static HTTP server. Actual login and dashboard data require the API and PostgreSQL to be running too.

### Backend and persistence

- FastAPI backend under `backend/app/`.
- PostgreSQL persistence via SQLAlchemy and psycopg.
- Alembic migration files under `backend/alembic/`.
- `backend/app/routers/auth.py`: login, current session (`/me`) and logout.
- `backend/app/routers/orders.py`: summary, paginated/searchable/filterable/sortable list, order detail/history, create, field update and status update.
- `backend/app/routers/health.py`: liveness/readiness endpoints.
- Admin passwords are hashed; admin sessions use an HTTP-only cookie and state-changing operations use CSRF protection.
- Seed utility: `python -m app.seed_data --count N`, supporting 1 through 10,000 and refusing to duplicate existing order seed data.
- There is no order DELETE API at present. Automated tests remove only their generated test records directly from the configured test database.

## Automation framework

- `pytest.ini` defines `test/` discovery, verbose output, and `api`, `ui`, and `regression` markers.
- `requirements.txt` pins Playwright Python to `1.66.0`; local verification reported Python Playwright 1.66.0 and Chromium installed.
- Browser fixtures live in `test/fixtures/browser_fixtures.py`; they launch Chromium and create a fresh context/page per test. `PLAYWRIGHT_HEADLESS=false` enables visible execution.
- EGMA API fixtures in `test/fixtures/app_api_fixtures.py` log in, attach the CSRF token, and clean up test-created order IDs.
- Page objects: `test/pages/egma_login_page.py`, `test/pages/egma_dashboard_page.py`.
- Gherkin dashboard scenarios: `test/features/egma_dashboard.feature`; step definitions: `test/step_definitions/test_egma_dashboard_steps.py`.
- Browser smoke/workflow tests: `test/step_definitions/test_browser_smoke.py`.
- EGMA API tests: `test/api_tests/test_egma_auth_api.py` and `test/api_tests/test_egma_orders_api.py`.
- JSONPlaceholder examples remain in `test/api_tests/test_posts_api.py` and `test/api_tests/test_users_api.py`; they are external practice tests and not the EGMA application's API.

The EGMA suite currently covers authentication access, invalid login, logout, order list/search/filter/detail, validation failures, create/edit/status workflows, history, pagination boundaries and UI create/status flow. Pytest successfully collected 39 tests after the recent automation changes. The suite has **not yet been run end-to-end** against a live database and application in this working session.

## Recent work and known status

- Frontend is connected to the backend API; application scope is currently two screens: admin login and order dashboard.
- Added API and UI automation for the EGMA workflows above, plus setup instructions in `README.md`.
- Fixed a dashboard state issue after creating an order: the visible search/filter fields and JavaScript state are synchronized before the order list reloads.
- Static JavaScript syntax checks passed, and pytest collection passed (39 tests).
- At last runtime check, PostgreSQL did not respond on port 5432 and the API/frontend were not listening on ports 8000/3000. Therefore API/UI tests could not be executed and must not be described as passing yet.
- Tests requiring admin credentials use `EGMA_ADMIN_USERNAME` and `EGMA_ADMIN_PASSWORD`; order cleanup uses `EGMA_TEST_DATABASE_URL` (it can fall back to `DATABASE_URL`). Put real values only in the ignored local `.env`. Never print, paste, commit, or add real secrets to this handoff or `.env.example`.
- Keep `EGMA_TEST_DATABASE_URL` pointed at the local test/development database. Tests create uniquely named records and delete only those returned order IDs.

## Local run and verification commands

Run commands from the project root unless indicated otherwise.

1. Start the local PostgreSQL service if it is stopped:

   ```bash
   sudo systemctl start postgresql
   pg_isready
   ```

2. Start the backend in a separate terminal:

   ```bash
   source venv/bin/activate
   set -a
   source .env
   set +a
   cd backend
   uvicorn app.main:app --reload
   ```

3. Start the frontend in another terminal:

   ```bash
   python3 -m http.server 3000 --directory application
   ```

4. View the login page at `http://127.0.0.1:3000/login.html`. Use the admin account created locally. The API docs are at `http://127.0.0.1:8000/docs`.

5. In a test terminal, activate the virtual environment and load `.env` as above, then run EGMA API tests:

   ```bash
   pytest -m api test/api_tests/test_egma_auth_api.py test/api_tests/test_egma_orders_api.py
   ```

6. Run browser tests visibly:

   ```bash
   PLAYWRIGHT_HEADLESS=false pytest -m ui
   ```

   For headless browser execution, use `pytest -m ui`.

If PostgreSQL is not available, do not run data-mutating integration tests. First verify the API health endpoints and that `.env` points to the intended local database.

## Gaps and next steps

### Immediate next task

Bring up local PostgreSQL, backend and frontend; inspect the login page visually; sign in; then run the EGMA API and visible UI suites. Fix any failures based on the actual response or browser output. Report passed and blocked tests separately.

### Automation improvements after initial verification

- Add failure screenshots and Playwright traces in a dedicated artifact directory.
- Expand UI coverage for sorting, pagination, order detail/edit, logout and validation/empty/error states.
- Add API checks for response contracts/headers, query parameter boundaries, and CSRF/auth behavior where useful.
- Keep test data isolated and cleanup reliable; consider a dedicated test database before CI.
- Separate external JSONPlaceholder examples from EGMA test selection so EGMA regression runs stay deterministic.

### Docker, Kubernetes and CI/CD preparation

- Add a backend Dockerfile and a frontend static-server image or ingress-served static assets; define development services with Docker Compose.
- Move secrets to runtime environment variables/Kubernetes Secrets; never bake `.env` into an image.
- Add health/readiness probes and configure frontend-to-API routing, CORS, allowed origins and secure cookies for deployed HTTPS.
- For Kubernetes, deploy stateless frontend/backend workloads and a PostgreSQL service with a PersistentVolumeClaim, migration job, resource limits and probes. For this learning-scale dataset, PostgreSQL is sufficient; persistent storage and backups still matter.
- Decide where backups will live (not only on the database host), define and test restore steps, and keep schema migrations part of releases. User's local dump can serve as a learning backup, but a copy only on the same machine does not protect against machine/disk loss.
- Add CI stages for lint/static checks, API tests, browser tests, image build and deployment. CI needs a disposable database and admin test account supplied via protected secrets.
- Kubernetes deployment is not ready until image build, configuration/secrets, persistence/backup/restore, ingress/TLS, migration process and end-to-end smoke tests are demonstrated.

## Guidance for the next engineer/model

- Read `agents.md` and inspect actual source before assuming behavior.
- Preserve the user's agreed order: stabilize API/storage, verify frontend, complete automation/manual testing, then Docker/Kubernetes/CI.
- Keep real credentials private. Do not read or display `.env` contents in summaries.
- Do not claim tests pass based only on collection or syntax checks.
- Keep scope at two UI pages for now: login and order dashboard. Do not add unrelated product screens without a requirement.
- Make the next change only after confirming the failing behavior or required feature in the source and/or a reproducible test.
