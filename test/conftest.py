import pytest

from test.fixtures.browser_fixtures import (
    authenticated_context,
    authenticated_page,
    browser,
    browser_context,
    egma_auth_state,
    page,
)
from test.fixtures.app_api_fixtures import (
    admin_credentials,
    created_test_order,
    egma_api_client,
    temporary_admin_user,
    test_data_cleanup,
    unauthenticated_egma_api_client,
)


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)
