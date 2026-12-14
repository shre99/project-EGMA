Feature: EGMA Admin Login and Password Recovery

  As an EGMA administrator
  I want to sign in securely, toggle password visibility, and recover my password
  So that I can access the order dashboard reliably

  Scenario: Display EGMA admin login page controls
    Given the admin is on the EGMA login page
    Then the login screen should display all sign-in controls

  Scenario: Sign in successfully with valid admin credentials
    Given a registered temporary admin exists
    And the admin is on the EGMA login page
    When the admin signs in with valid credentials
    Then the admin should be redirected to the order dashboard
    And the dashboard should display the signed-in admin username

  Scenario Outline: Reject sign-in with invalid or missing credentials
    Given a registered temporary admin exists
    And the admin is on the EGMA login page
    When the admin attempts to sign in with username "<username>" and password "<password>"
    Then the login page should remain active
    And an authentication error "<error_message>" should be shown

    Examples:
      | username        | password          | error_message                      |
      | <valid_admin>   | wrong-password-1  | Username or password is incorrect. |
      | unknown-admin-x | SomePassword123!  | Username or password is incorrect. |
      | <empty>         | SomePassword123!  | Username is required.              |
      | <valid_admin>   | <empty>           | Password is required.              |

  Scenario: Toggle password visibility while entering a password
    Given the admin is on the EGMA login page
    When the admin enters a password and clicks the visibility toggle button
    Then the password field should reveal the entered text
    When the admin clicks the visibility toggle button again
    Then the password field should mask the entered text

  Scenario: Remember admin username across sign-out and reload
    Given a registered temporary admin exists
    And the admin is on the EGMA login page
    When the admin enables remember username and signs in with valid credentials
    Then the admin should be redirected to the order dashboard
    When the admin logs out from the dashboard
    Then the login page should prefill the remembered username

  Scenario: Redirect authenticated admin from login page to dashboard
    Given a registered temporary admin exists
    And the admin is on the EGMA login page
    When the admin signs in with valid credentials
    Then the admin should be redirected to the order dashboard
    When the admin navigates back to the login page
    Then the admin should be redirected to the order dashboard

  Scenario: Log out from the dashboard back to the login page
    Given a registered temporary admin exists
    And the admin is on the EGMA login page
    When the admin signs in with valid credentials
    And the admin logs out from the dashboard
    Then the login page should be displayed
    When the admin tries to open the dashboard directly
    Then the login page should be displayed

  Scenario: Request a password reset token from the forgot password view
    Given a registered temporary admin exists
    And the admin is on the EGMA login page
    When the admin requests a password reset for their username
    Then a password reset confirmation message should be displayed
    And an active hashed reset token should exist for the admin

  Scenario: Navigate back from forgot password to sign in
    Given the admin is on the EGMA login page
    When the admin opens the forgot password view and returns to sign in
    Then the login screen should display all sign-in controls

  Scenario: Reset password using a valid reset link and sign in with the new password
    Given a registered temporary admin exists with a valid reset token
    When the admin opens the login page with the reset token
    And the admin submits a new valid password "NewBddPassword!2026"
    Then the sign-in screen should show a password reset success notice
    When the admin signs in with the new password "NewBddPassword!2026"
    Then the admin should be redirected to the order dashboard

  Scenario: Show an error when opening an expired reset link
    Given a registered temporary admin exists with an expired reset token
    When the admin opens the login page with the reset token
    Then an authentication error "This reset link is invalid or has expired. Request a new token." should be shown

  Scenario Outline: Validate reset password form submissions
    Given a registered temporary admin exists with a valid reset token
    When the admin opens the login page with the reset token
    And the admin submits reset token "<token>" with new password "<new_password>" and confirmation "<confirm_password>"
    Then an authentication error "<error_message>" should be shown

    Examples:
      | token         | new_password   | confirm_password | error_message                                           |
      | <valid_token> | ValidPass!2026 | DifferentPass!1  | Passwords do not match.                                 |
      | <valid_token> | short          | short            | New password must be at least 8 non-space characters.   |
      | <empty>       | ValidPass!2026 | ValidPass!2026   | Reset token is required.                                |

  Scenario: Reject forged session token when trying to open the dashboard
    Given a forged session token is injected into the browser
    When the admin tries to open the dashboard directly
    Then the login page should be displayed
    And the dashboard should not be accessible

  Scenario: Reject forged reset token in the password reset form
    Given the admin is on the EGMA login page
    When the admin enters a forged reset token "forged-reset-token-attempt-987654321" with new password "ForgedAttempt!2026"
    Then the login page should remain active
    And an authentication error "Reset token is invalid or has expired" should be shown
    And the dashboard should not be accessible

  Scenario: Request a password reset token with a matching WhatsApp number
    Given a registered temporary admin exists with a unique WhatsApp number
    And the admin is on the EGMA login page
    When the admin requests a password reset for their username and registered WhatsApp number
    Then a password reset confirmation message should be displayed
    And an active hashed reset token should exist for the admin

  Scenario: Do not generate a reset token when WhatsApp number does not match
    Given a registered temporary admin exists with a unique WhatsApp number
    And the admin is on the EGMA login page
    When the admin requests a password reset for their username and WhatsApp number "+15550000099"
    Then a password reset confirmation message should be displayed
    And no active reset token should exist for the admin

  Scenario: Reject invalid WhatsApp number format in forgot password form
    Given a registered temporary admin exists with a unique WhatsApp number
    And the admin is on the EGMA login page
    When the admin requests a password reset for their username and WhatsApp number "98765"
    Then an authentication error "Enter a valid WhatsApp number in international format (e.g. +919876543210)." should be shown
