import re

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenarios, then, when

from test.pages.egma_dashboard_page import EGMADashboardPage
from test.pages.egma_login_page import EGMALoginPage
from test.settings import EGMA_API_BASE_URL


scenarios("../features/login.feature")
pytestmark = [pytest.mark.ui, pytest.mark.regression]


def _resolve_placeholder(value: str, context: dict[str, object]) -> str:
    if value == "<empty>":
        return ""
    if value == "<valid_admin>":
        admin = context["admin"]
        return str(admin["username"])
    if value == "<valid_token>":
        return str(context["reset_token"])
    return value


@pytest.fixture
def login_context() -> dict[str, object]:
    return {}


@given("a registered temporary admin exists")
def register_temporary_admin(temporary_admin_user, login_context):
    login_context["admin"] = temporary_admin_user


@given("a registered temporary admin exists with a unique WhatsApp number")
def register_temporary_admin_with_unique_whatsapp(temporary_admin_user, login_context):
    login_context["whatsapp_number"] = temporary_admin_user["set_whatsapp_number"]()
    login_context["admin"] = temporary_admin_user


@given("a registered temporary admin exists with a valid reset token")
def register_admin_with_valid_reset_token(temporary_admin_user, login_context):
    login_context["admin"] = temporary_admin_user
    login_context["reset_token"] = temporary_admin_user["create_reset_token"](
        expires_in_minutes=15
    )


@given("a registered temporary admin exists with an expired reset token")
def register_admin_with_expired_reset_token(temporary_admin_user, login_context):
    login_context["admin"] = temporary_admin_user
    login_context["reset_token"] = temporary_admin_user["create_reset_token"](
        expires_in_minutes=-10
    )


@given("the admin is on the EGMA login page", target_fixture="login_page")
def open_login_page(page):
    login = EGMALoginPage(page)
    login.open()
    return login


@given("a forged session token is injected into the browser")
def inject_forged_session_token(browser_context, page):
    login = EGMALoginPage(page)
    login.open()
    page.evaluate(
        "() => sessionStorage.setItem('egmaCsrfToken', 'forged-csrf-token-invalid-1234567890')"
    )
    browser_context.add_cookies(
        [
            {
                "name": "egma_session",
                "value": "forged-session-token-invalid-1234567890",
                "url": f"{EGMA_API_BASE_URL}/api",
                "httpOnly": True,
                "sameSite": "Lax",
            },
            {
                "name": "egma_csrf",
                "value": "forged-csrf-token-invalid-1234567890",
                "url": f"{EGMA_API_BASE_URL}/",
                "sameSite": "Lax",
            },
        ]
    )


@when("the admin opens the login page with the reset token", target_fixture="login_page")
def open_login_page_with_reset_token(page, login_context):
    login = EGMALoginPage(page)
    login.open_with_reset_token(str(login_context["reset_token"]))
    return login


@when("the admin signs in with valid credentials")
def sign_in_valid_admin(login_page, login_context):
    admin = login_context["admin"]
    login_page.sign_in(str(admin["username"]), str(admin["password"]))


@when(
    parsers.parse(
        'the admin attempts to sign in with username "{username}" and password "{password}"'
    )
)
def sign_in_with_values(login_page, login_context, username, password):
    resolved_user = _resolve_placeholder(username, login_context)
    resolved_pass = _resolve_placeholder(password, login_context)
    login_page.sign_in(resolved_user, resolved_pass)


@when("the admin enters a password and clicks the visibility toggle button")
def enter_password_and_show(login_page):
    login_page.password_input.fill("VisibleSecret123")
    login_page.toggle_password_visibility()


@when("the admin clicks the visibility toggle button again")
def click_visibility_toggle_again(login_page):
    login_page.toggle_password_visibility()


@when("the admin enables remember username and signs in with valid credentials")
def remember_username_and_sign_in(login_page, login_context):
    admin = login_context["admin"]
    login_page.set_remember_username(True)
    login_page.sign_in(str(admin["username"]), str(admin["password"]))


@when("the admin navigates back to the login page")
def navigate_to_login_page(login_page):
    login_page.open()


@when("the admin logs out from the dashboard")
def log_out_from_dashboard(page):
    dashboard = EGMADashboardPage(page)
    expect(dashboard.dashboard_heading).to_be_visible()
    dashboard.log_out()


@when("the admin tries to open the dashboard directly")
def open_dashboard_directly(page):
    dashboard = EGMADashboardPage(page)
    dashboard.open()


@when("the admin requests a password reset for their username")
def request_password_reset(login_page, login_context):
    admin = login_context["admin"]
    login_page.request_password_reset(str(admin["username"]))


@when("the admin requests a password reset for their username and registered WhatsApp number")
def request_password_reset_with_registered_whatsapp(login_page, login_context):
    admin = login_context["admin"]
    login_page.request_password_reset(
        str(admin["username"]),
        str(login_context["whatsapp_number"]),
    )


@when(
    parsers.parse(
        'the admin requests a password reset for their username and WhatsApp number "{whatsapp_number}"'
    )
)
def request_password_reset_with_whatsapp(login_page, login_context, whatsapp_number):
    admin = login_context["admin"]
    registered = str(login_context.get("whatsapp_number", ""))
    target_number = (
        "+15550000088" if whatsapp_number == registered else whatsapp_number
    )
    login_page.request_password_reset(str(admin["username"]), target_number)


@when("the admin opens the forgot password view and returns to sign in")
def open_and_close_forgot_password(login_page):
    login_page.open_forgot_password()
    expect(login_page.forgot_heading).to_be_visible()
    login_page.return_to_sign_in_from_forgot()


@when(parsers.parse('the admin submits a new valid password "{new_password}"'))
def submit_new_valid_password(login_page, new_password):
    login_page.submit_new_password(new_password)


@when(parsers.parse('the admin signs in with the new password "{new_password}"'))
def sign_in_with_new_password(login_page, login_context, new_password):
    admin = login_context["admin"]
    login_page.sign_in(str(admin["username"]), new_password)


@when(
    parsers.parse(
        'the admin submits reset token "{token}" with new password "{new_password}" and confirmation "{confirm_password}"'
    )
)
def submit_reset_password_values(
    login_page,
    login_context,
    token,
    new_password,
    confirm_password,
):
    resolved_token = _resolve_placeholder(token, login_context)
    login_page.submit_new_password(
        new_password=new_password,
        confirm_password=confirm_password,
        token=resolved_token,
    )


@when(
    parsers.parse(
        'the admin enters a forged reset token "{token}" with new password "{new_password}"'
    )
)
def submit_forged_reset_token(login_page, token, new_password):
    login_page.open_forgot_password()
    login_page.open_reset_token_view()
    login_page.submit_new_password(new_password=new_password, token=token)


@then("the login screen should display all sign-in controls")
def verify_sign_in_controls(page, login_page):
    expect(page).to_have_title("Admin Login | EGMA")
    expect(login_page.login_heading).to_be_visible()
    expect(login_page.username_input).to_be_visible()
    expect(login_page.password_input).to_be_visible()
    expect(login_page.password_toggle_button).to_be_visible()
    expect(login_page.remember_username_checkbox).to_be_visible()
    expect(login_page.forgot_password_button).to_be_visible()
    expect(login_page.sign_in_button).to_be_visible()


@then("the admin should be redirected to the order dashboard")
def verify_redirected_to_dashboard(page):
    expect(page).to_have_url(re.compile(r".*/index\.html$"))
    dashboard = EGMADashboardPage(page)
    expect(dashboard.dashboard_heading).to_be_visible()


@then("the dashboard should display the signed-in admin username")
def verify_dashboard_admin_username(page, login_context):
    dashboard = EGMADashboardPage(page)
    admin = login_context["admin"]
    expect(dashboard.admin_name).to_have_text(str(admin["username"]))


@then("the login page should remain active")
def verify_login_page_active(page):
    expect(page).to_have_url(re.compile(r".*/login\.html$"))


@then("the login page should be displayed")
def verify_login_page_displayed(page):
    expect(page).to_have_url(re.compile(r".*/login\.html$"))
    login = EGMALoginPage(page)
    expect(login.login_heading).to_be_visible()


@then(parsers.parse('an authentication error "{error_message}" should be shown'))
def verify_authentication_error(page, error_message):
    login = EGMALoginPage(page)
    expect(login.error_message).to_be_visible()
    expect(login.error_message).to_have_text(error_message)


@then("the password field should reveal the entered text")
def verify_password_revealed(login_page):
    expect(login_page.password_input).to_have_attribute("type", "text")
    expect(login_page.password_toggle_button).to_have_attribute("aria-pressed", "true")


@then("the password field should mask the entered text")
def verify_password_masked(login_page):
    expect(login_page.password_input).to_have_attribute("type", "password")
    expect(login_page.password_toggle_button).to_have_attribute("aria-pressed", "false")


@then("the login page should prefill the remembered username")
def verify_remembered_username_prefilled(page, login_context):
    expect(page).to_have_url(re.compile(r".*/login\.html$"))
    login = EGMALoginPage(page)
    admin = login_context["admin"]
    expect(login.username_input).to_have_value(str(admin["username"]))
    expect(login.remember_username_checkbox).to_be_checked()


@then("a password reset confirmation message should be displayed")
def verify_reset_request_confirmation(login_page):
    expect(login_page.forgot_status_message).to_be_visible()
    expect(login_page.forgot_status_message).to_contain_text("reset token")


@then("an active hashed reset token should exist for the admin")
def verify_active_hashed_token_exists(login_context):
    admin = login_context["admin"]
    hashes = admin["active_reset_token_hashes"]()
    assert len(hashes) == 1
    assert len(hashes[0]) == 64


@then("no active reset token should exist for the admin")
def verify_no_active_token_exists(login_context):
    admin = login_context["admin"]
    assert admin["active_reset_token_hashes"]() == []


@then("the sign-in screen should show a password reset success notice")
def verify_password_reset_success_notice(login_page):
    expect(login_page.login_heading).to_be_visible()
    expect(login_page.login_notice).to_be_visible()
    expect(login_page.login_notice).to_contain_text("Password has been reset")


@then("the dashboard should not be accessible")
def verify_dashboard_not_accessible(page):
    dashboard = EGMADashboardPage(page)
    expect(dashboard.dashboard_heading).to_be_hidden()
    expect(page).not_to_have_url(re.compile(r".*/index\.html$"))
