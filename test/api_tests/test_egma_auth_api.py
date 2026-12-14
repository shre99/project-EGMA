import pytest


pytestmark = [pytest.mark.api, pytest.mark.regression]


def test_orders_require_admin_login(unauthenticated_egma_api_client):
    response = unauthenticated_egma_api_client.get("/api/orders")

    assert response.status_code == 401


def test_order_summary_requires_admin_login(unauthenticated_egma_api_client):
    response = unauthenticated_egma_api_client.get("/api/orders/summary")

    assert response.status_code == 401


def test_admin_can_read_current_session(egma_api_client, admin_credentials):
    username, _ = admin_credentials

    response = egma_api_client.get("/api/auth/me")

    assert response.status_code == 200
    assert response.json()["username"] == username
    assert response.json()["role"] == "admin"


def test_login_rejects_invalid_password(unauthenticated_egma_api_client, admin_credentials):
    username, _ = admin_credentials

    response = unauthenticated_egma_api_client.post(
        "/api/auth/login",
        json={"username": username, "password": "definitely-not-the-admin-password"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username or password"


def test_admin_can_log_out(egma_api_client):
    response = egma_api_client.post("/api/auth/logout")

    assert response.status_code == 200
    assert response.json()["message"] == "Logged out"
    assert egma_api_client.get("/api/auth/me").status_code == 401


def test_forgot_password_creates_hashed_reset_token(
    unauthenticated_egma_api_client,
    temporary_admin_user,
):
    response = unauthenticated_egma_api_client.post(
        "/api/auth/forgot-password",
        json={"username": temporary_admin_user["username"]},
    )

    assert response.status_code == 200
    assert "reset token" in response.json()["message"].lower()
    active_hashes = temporary_admin_user["active_reset_token_hashes"]()
    assert len(active_hashes) == 1
    assert len(active_hashes[0]) == 64


def test_forgot_password_does_not_enumerate_unknown_username(
    unauthenticated_egma_api_client,
):
    response = unauthenticated_egma_api_client.post(
        "/api/auth/forgot-password",
        json={"username": "nonexistent-admin-account"},
    )

    assert response.status_code == 200
    assert "reset token" in response.json()["message"].lower()


def test_forgot_password_rejects_empty_username(unauthenticated_egma_api_client):
    response = unauthenticated_egma_api_client.post(
        "/api/auth/forgot-password",
        json={"username": ""},
    )

    assert response.status_code == 422


def test_reset_token_validation_checks_token_state(
    unauthenticated_egma_api_client,
    temporary_admin_user,
):
    valid_token = temporary_admin_user["create_reset_token"]()
    expired_token = temporary_admin_user["create_reset_token"](expires_in_minutes=-5)

    valid_response = unauthenticated_egma_api_client.get(
        "/api/auth/reset-password/validate",
        params={"token": valid_token},
    )
    expired_response = unauthenticated_egma_api_client.get(
        "/api/auth/reset-password/validate",
        params={"token": expired_token},
    )
    unknown_response = unauthenticated_egma_api_client.get(
        "/api/auth/reset-password/validate",
        params={"token": "unknown-reset-token-value"},
    )

    assert valid_response.status_code == 200
    assert valid_response.json()["valid"] is True
    assert expired_response.status_code == 200
    assert expired_response.json()["valid"] is False
    assert unknown_response.status_code == 200
    assert unknown_response.json()["valid"] is False


def test_reset_password_updates_password_revokes_sessions_and_invalidates_token(
    unauthenticated_egma_api_client,
    temporary_admin_user,
):
    login_response = unauthenticated_egma_api_client.post(
        "/api/auth/login",
        json={
            "username": temporary_admin_user["username"],
            "password": temporary_admin_user["password"],
        },
    )
    assert login_response.status_code == 200
    assert unauthenticated_egma_api_client.get("/api/auth/me").status_code == 200

    reset_token = temporary_admin_user["create_reset_token"]()
    new_password = "UpdatedSecurePassword!2026"
    reset_response = unauthenticated_egma_api_client.post(
        "/api/auth/reset-password",
        json={"token": reset_token, "newPassword": new_password},
    )

    assert reset_response.status_code == 200
    assert "password has been reset" in reset_response.json()["message"].lower()
    assert unauthenticated_egma_api_client.get("/api/auth/me").status_code == 401

    old_login = unauthenticated_egma_api_client.post(
        "/api/auth/login",
        json={
            "username": temporary_admin_user["username"],
            "password": temporary_admin_user["password"],
        },
    )
    assert old_login.status_code == 401

    new_login = unauthenticated_egma_api_client.post(
        "/api/auth/login",
        json={
            "username": temporary_admin_user["username"],
            "password": new_password,
        },
    )
    assert new_login.status_code == 200

    reuse_response = unauthenticated_egma_api_client.post(
        "/api/auth/reset-password",
        json={"token": reset_token, "newPassword": "AnotherPassword!2026"},
    )
    assert reuse_response.status_code == 400


def test_reset_password_rejects_expired_token(
    unauthenticated_egma_api_client,
    temporary_admin_user,
):
    expired_token = temporary_admin_user["create_reset_token"](expires_in_minutes=-10)

    response = unauthenticated_egma_api_client.post(
        "/api/auth/reset-password",
        json={"token": expired_token, "newPassword": "ValidPassword123"},
    )

    assert response.status_code == 400


def test_reset_password_rejects_short_password(
    unauthenticated_egma_api_client,
    temporary_admin_user,
):
    reset_token = temporary_admin_user["create_reset_token"]()

    response = unauthenticated_egma_api_client.post(
        "/api/auth/reset-password",
        json={"token": reset_token, "newPassword": "short"},
    )

    assert response.status_code == 422


def test_forged_session_and_csrf_tokens_are_rejected(unauthenticated_egma_api_client):
    unauthenticated_egma_api_client.session.cookies.set(
        "egma_session",
        "forged-session-token-invalid-1234567890",
        path="/api",
    )
    unauthenticated_egma_api_client.session.cookies.set(
        "egma_csrf",
        "forged-csrf-token-invalid-1234567890",
        path="/",
    )
    unauthenticated_egma_api_client.session.headers.update(
        {"X-CSRF-Token": "forged-csrf-token-invalid-1234567890"}
    )

    assert unauthenticated_egma_api_client.get("/api/auth/me").status_code == 401
    assert unauthenticated_egma_api_client.get("/api/orders").status_code == 401
    create_response = unauthenticated_egma_api_client.post(
        "/api/orders",
        json={"lensType": "Single Vision", "store": "pytest-forged-token"},
    )
    assert create_response.status_code == 401


def test_forged_reset_token_is_rejected(unauthenticated_egma_api_client):
    response = unauthenticated_egma_api_client.post(
        "/api/auth/reset-password",
        json={
            "token": "forged-reset-token-invalid-1234567890",
            "newPassword": "ForgedAttempt!2026",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Reset token is invalid or has expired"


def test_forgot_password_with_matching_whatsapp_creates_reset_token(
    unauthenticated_egma_api_client,
    temporary_admin_user,
):
    registered_whatsapp = temporary_admin_user["set_whatsapp_number"]()
    formatted_whatsapp = f"{registered_whatsapp[:5]} {registered_whatsapp[5:8]}-{registered_whatsapp[8:]}"

    response = unauthenticated_egma_api_client.post(
        "/api/auth/forgot-password",
        json={
            "username": temporary_admin_user["username"],
            "whatsappNumber": formatted_whatsapp,
        },
    )

    assert response.status_code == 200
    assert "reset token" in response.json()["message"].lower()
    active_hashes = temporary_admin_user["active_reset_token_hashes"]()
    assert len(active_hashes) == 1
    assert len(active_hashes[0]) == 64


def test_forgot_password_with_mismatched_whatsapp_does_not_create_token(
    unauthenticated_egma_api_client,
    temporary_admin_user,
):
    registered_whatsapp = temporary_admin_user["set_whatsapp_number"]()
    wrong_whatsapp = (
        "+15550000001" if registered_whatsapp != "+15550000001" else "+15550000002"
    )

    mismatch_response = unauthenticated_egma_api_client.post(
        "/api/auth/forgot-password",
        json={
            "username": temporary_admin_user["username"],
            "whatsappNumber": wrong_whatsapp,
        },
    )
    missing_response = unauthenticated_egma_api_client.post(
        "/api/auth/forgot-password",
        json={"username": temporary_admin_user["username"]},
    )

    assert mismatch_response.status_code == 200
    assert missing_response.status_code == 200
    assert temporary_admin_user["active_reset_token_hashes"]() == []


def test_forgot_password_rejects_invalid_whatsapp_format(
    unauthenticated_egma_api_client,
    temporary_admin_user,
):
    response = unauthenticated_egma_api_client.post(
        "/api/auth/forgot-password",
        json={
            "username": temporary_admin_user["username"],
            "whatsappNumber": "98765",
        },
    )

    assert response.status_code == 422
