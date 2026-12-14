from collections.abc import Generator
from datetime import datetime, timezone
from pathlib import Path
import re

import pytest
from playwright.sync_api import Browser, BrowserContext, Page, expect, sync_playwright

from test.pages.egma_dashboard_page import EGMADashboardPage
from test.pages.egma_login_page import EGMALoginPage
from test.settings import EGMA_API_BASE_URL, PLAYWRIGHT_HEADLESS


TEST_ROOT = Path(__file__).resolve().parents[1]
SCREENSHOTS_DIR = TEST_ROOT / "screenshots"
TRACES_DIR = TEST_ROOT / "traces"


def _artifact_basename(node_id: str) -> str:
    safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", node_id).strip("_")
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return f"{safe_name[:120]}_{timestamp}"


def _test_failed(node) -> bool:
    for phase in ("rep_setup", "rep_call"):
        report = getattr(node, phase, None)
        if report is not None and report.failed:
            return True
    return False


def _managed_context(
    browser: Browser,
    request,
    *,
    storage_state: dict[str, object] | None = None,
) -> Generator[BrowserContext, None, None]:
    context = (
        browser.new_context(storage_state=storage_state)
        if storage_state is not None
        else browser.new_context()
    )
    context.tracing.start(screenshots=True, snapshots=True, sources=True)

    yield context

    try:
        if _test_failed(request.node):
            TRACES_DIR.mkdir(parents=True, exist_ok=True)
            trace_path = TRACES_DIR / f"{_artifact_basename(request.node.nodeid)}.zip"
            context.tracing.stop(path=str(trace_path))
        else:
            context.tracing.stop()
    finally:
        context.close()


def _managed_page(context: BrowserContext, request) -> Generator[Page, None, None]:
    page = context.new_page()

    yield page

    if _test_failed(request.node) and not page.is_closed():
        SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
        screenshot_path = (
            SCREENSHOTS_DIR / f"{_artifact_basename(request.node.nodeid)}.png"
        )
        page.screenshot(path=str(screenshot_path), full_page=True)


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=PLAYWRIGHT_HEADLESS)

        yield browser

        browser.close()


@pytest.fixture(scope="session")
def egma_auth_state(
    browser: Browser,
    admin_credentials: tuple[str, str],
) -> Generator[dict[str, object], None, None]:
    """Authenticate once via the EGMA login screen and reuse storage_state across dashboard tests."""
    setup_context = browser.new_context()
    setup_page = setup_context.new_page()
    try:
        login = EGMALoginPage(setup_page)
        login.open()
        login.sign_in(*admin_credentials)
        dashboard = EGMADashboardPage(setup_page)
        expect(dashboard.dashboard_heading).to_be_visible()
        expect(dashboard.order_rows.first).to_be_visible()
        storage_state = setup_context.storage_state()
    finally:
        setup_context.close()

    try:
        yield storage_state
    finally:
        csrf_cookie = next(
            (
                cookie["value"]
                for cookie in storage_state.get("cookies", [])
                if cookie.get("name") == "egma_csrf"
            ),
            "",
        )
        cleanup_context = browser.new_context(storage_state=storage_state)
        try:
            headers = {"X-CSRF-Token": csrf_cookie} if csrf_cookie else {}
            cleanup_context.request.post(
                f"{EGMA_API_BASE_URL}/api/auth/logout",
                headers=headers,
            )
        finally:
            cleanup_context.close()


@pytest.fixture(scope="function")
def browser_context(browser: Browser, request):
    yield from _managed_context(browser, request)


@pytest.fixture(scope="function")
def page(browser_context: BrowserContext, request):
    yield from _managed_page(browser_context, request)


@pytest.fixture(scope="function")
def authenticated_context(
    browser: Browser,
    request,
    egma_auth_state: dict[str, object],
):
    yield from _managed_context(browser, request, storage_state=egma_auth_state)


@pytest.fixture(scope="function")
def authenticated_page(authenticated_context: BrowserContext, request):
    yield from _managed_page(authenticated_context, request)
