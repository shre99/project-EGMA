import re

import pytest
from playwright.sync_api import expect
from test.pages.egma_dashboard_page import EGMADashboardPage
from test.pages.egma_login_page import EGMALoginPage


pytestmark = [pytest.mark.ui, pytest.mark.regression]

@pytest.mark.ui
def test_egma_login_screen_opens(page):
    login = EGMALoginPage(page)
    login.open()

    expect(page).to_have_title("Admin Login | EGMA")
    expect(login.username_input).to_be_visible()
    expect(login.password_input).to_be_visible()
    expect(login.sign_in_button).to_be_visible()


@pytest.mark.ui
def test_admin_can_sign_in_from_login_screen(page, admin_credentials):
    login = EGMALoginPage(page)
    login.open()
    login.sign_in(*admin_credentials)

    expect(page).to_have_url(re.compile(r".*/index\.html$"))
    expect(page.get_by_role("heading", name="Order Dashboard")).to_be_visible()


@pytest.mark.ui
def test_login_rejects_invalid_password(page, admin_credentials):
    username, _ = admin_credentials
    login = EGMALoginPage(page)
    login.open()
    login.sign_in(username, "definitely-not-the-admin-password")

    expect(login.error_message).to_have_text("Username or password is incorrect.")
    expect(page).to_have_url(re.compile(r".*/login\.html$"))


@pytest.mark.ui
def test_admin_can_create_order_and_update_its_status(
    page,
    admin_credentials,
    test_data_cleanup,
):
    login = EGMALoginPage(page)
    login.open()
    login.sign_in(*admin_credentials)

    dashboard = EGMADashboardPage(page)
    expect(dashboard.dashboard_heading).to_be_visible()
    dashboard.open_create_order_dialog()
    expect(dashboard.create_order_dialog).to_be_visible()
    dashboard.create_order("Progressive", "pytest-ui-order")

    expect(dashboard.search_input).to_have_value(re.compile(r"^EGMA\d+$"))
    order_id = dashboard.search_input.input_value()
    test_data_cleanup(order_id)
    order_row = dashboard.order_row(order_id)
    expect(order_row).to_be_visible()
    expect(order_row).to_contain_text("New")

    dashboard.open_order_details(order_id)
    expect(dashboard.order_details_dialog).to_be_visible()
    dashboard.update_order_status("Processing")
    expect(dashboard.order_details_dialog).to_contain_text("Processing")
    expect(dashboard.order_details_dialog).to_contain_text("New → Processing")


@pytest.mark.ui
def test_login_password_visibility_toggle(page):
    login = EGMALoginPage(page)
    login.open()

    login.password_input.fill("SecretPassword123")
    expect(login.password_input).to_have_attribute("type", "password")
    expect(login.password_toggle_button).to_have_attribute("aria-pressed", "false")

    login.toggle_password_visibility()
    expect(login.password_input).to_have_attribute("type", "text")
    expect(login.password_toggle_button).to_have_attribute("aria-pressed", "true")

    login.toggle_password_visibility()
    expect(login.password_input).to_have_attribute("type", "password")
    expect(login.password_toggle_button).to_have_attribute("aria-pressed", "false")


@pytest.mark.ui
def test_forgot_password_request_shows_confirmation(page, temporary_admin_user):
    login = EGMALoginPage(page)
    login.open()

    login.request_password_reset(temporary_admin_user["username"])

    expect(login.forgot_status_message).to_be_visible()
    expect(login.forgot_status_message).to_contain_text("reset token")
    assert len(temporary_admin_user["active_reset_token_hashes"]()) == 1


@pytest.mark.ui
def test_reset_password_via_link_updates_password_and_allows_sign_in(
    page,
    temporary_admin_user,
):
    reset_token = temporary_admin_user["create_reset_token"]()
    new_password = "UiUpdatedPassword!2026"

    login = EGMALoginPage(page)
    login.open_with_reset_token(reset_token)

    expect(login.reset_token_input).to_have_value(reset_token)
    login.submit_new_password(new_password)

    expect(login.login_notice).to_be_visible()
    expect(login.login_notice).to_contain_text("Password has been reset")

    login.sign_in(temporary_admin_user["username"], new_password)
    expect(page).to_have_url(re.compile(r".*/index\.html$"))
    expect(page.get_by_role("heading", name="Order Dashboard")).to_be_visible()
