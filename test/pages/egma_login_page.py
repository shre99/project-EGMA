import re

from test.settings import EGMA_BASE_URL


class EGMALoginPage:
    def __init__(self, page):
        self.page = page

        self.login_view = page.locator("#loginView")
        self.forgot_password_view = page.locator("#forgotPasswordView")
        self.reset_password_view = page.locator("#resetPasswordView")

        self.login_heading = self.login_view.get_by_role("heading", name="Admin login")
        self.username_input = page.get_by_label("Username", exact=True)
        self.password_input = page.get_by_label("Password", exact=True)
        self.password_toggle_button = self.login_view.get_by_role(
            "button", name=re.compile(r"^(Show|Hide) password$")
        )
        self.remember_username_checkbox = page.get_by_label(
            "Remember username", exact=True
        )
        self.sign_in_button = page.get_by_role("button", name="Sign in")
        self.error_message = page.get_by_role("alert")
        self.login_notice = page.locator("#loginNotice")

        self.forgot_password_button = page.get_by_role("button", name="Forgot password?")
        self.forgot_heading = self.forgot_password_view.get_by_role(
            "heading", name="Reset your password"
        )
        self.forgot_username_input = page.get_by_label("Admin username", exact=True)
        self.forgot_whatsapp_input = page.get_by_label("WhatsApp number", exact=True)
        self.send_reset_token_button = page.get_by_role("button", name="Send reset token")
        self.forgot_status_message = page.locator("#forgotStatus")
        self.already_have_token_button = page.get_by_role(
            "button", name="Already have a reset token?"
        )
        self.back_from_forgot_button = self.forgot_password_view.get_by_role(
            "button", name="Back to sign in"
        )

        self.reset_heading = self.reset_password_view.get_by_role(
            "heading", name="Create new password"
        )
        self.reset_token_input = page.get_by_label("Reset token", exact=True)
        self.new_password_input = page.get_by_label("New password", exact=True)
        self.confirm_password_input = page.get_by_label(
            "Confirm new password", exact=True
        )
        self.update_password_button = page.get_by_role("button", name="Update password")
        self.back_from_reset_button = self.reset_password_view.get_by_role(
            "button", name="Back to sign in"
        )

    def open(self):
        self.page.goto(f"{EGMA_BASE_URL}/login.html")

    def open_with_reset_token(self, token: str):
        self.page.goto(f"{EGMA_BASE_URL}/login.html?reset_token={token}")

    def reload(self):
        self.page.reload()

    def fill_credentials(self, username: str, password: str):
        self.username_input.fill(username)
        self.password_input.fill(password)

    def set_remember_username(self, enabled: bool = True):
        if enabled:
            self.remember_username_checkbox.check()
        else:
            self.remember_username_checkbox.uncheck()

    def submit_sign_in(self):
        self.sign_in_button.click()

    def sign_in(self, username: str, password: str):
        self.fill_credentials(username, password)
        self.submit_sign_in()

    def toggle_password_visibility(self):
        self.password_toggle_button.click()

    def open_forgot_password(self):
        self.forgot_password_button.click()

    def return_to_sign_in_from_forgot(self):
        self.back_from_forgot_button.click()

    def request_password_reset(self, username: str, whatsapp_number: str | None = None):
        self.open_forgot_password()
        self.forgot_username_input.fill(username)
        if whatsapp_number is not None:
            self.forgot_whatsapp_input.fill(whatsapp_number)
        self.send_reset_token_button.click()

    def open_reset_token_view(self):
        self.already_have_token_button.click()

    def return_to_sign_in_from_reset(self):
        self.back_from_reset_button.click()

    def submit_new_password(
        self,
        new_password: str,
        confirm_password: str | None = None,
        token: str | None = None,
    ):
        if token is not None:
            self.reset_token_input.fill(token)
        self.new_password_input.fill(new_password)
        self.confirm_password_input.fill(
            new_password if confirm_password is None else confirm_password
        )
        self.update_password_button.click()
