from collections.abc import Callable, Generator
from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from uuid import uuid4

import pytest
from pwdlib import PasswordHash
from sqlalchemy import create_engine, text

from api.api_client import APIClient
from test.settings import (
    EGMA_ADMIN_PASSWORD,
    EGMA_ADMIN_USERNAME,
    EGMA_API_BASE_URL,
    EGMA_TEST_DATABASE_URL,
)


@pytest.fixture(scope="session")
def admin_credentials() -> tuple[str, str]:
    if not EGMA_ADMIN_USERNAME or not EGMA_ADMIN_PASSWORD:
        pytest.fail(
            "Set EGMA_ADMIN_USERNAME and EGMA_ADMIN_PASSWORD in your local environment "
            "before running EGMA integration tests."
        )
    return EGMA_ADMIN_USERNAME, EGMA_ADMIN_PASSWORD


@pytest.fixture
def unauthenticated_egma_api_client() -> Generator[APIClient, None, None]:
    client = APIClient(EGMA_API_BASE_URL)
    yield client
    client.close()


@pytest.fixture
def egma_api_client(admin_credentials: tuple[str, str]) -> Generator[APIClient, None, None]:
    username, password = admin_credentials
    client = APIClient(EGMA_API_BASE_URL)
    authenticated = False
    try:
        login_response = client.post(
            "/api/auth/login",
            json={"username": username, "password": password},
        )
        assert login_response.status_code == 200, "Admin API login failed"
        authenticated = True
        csrf_token = login_response.json()["csrfToken"]
        client.session.headers.update({"X-CSRF-Token": csrf_token})
        yield client
    finally:
        try:
            if authenticated:
                client.post("/api/auth/logout")
        finally:
            client.close()


@pytest.fixture
def test_data_cleanup() -> Generator[Callable[[str], None], None, None]:
    if not EGMA_TEST_DATABASE_URL:
        pytest.fail(
            "Set EGMA_TEST_DATABASE_URL so test-created orders can be removed safely."
        )

    order_ids: list[str] = []

    def register(order_id: str) -> None:
        order_ids.append(order_id)

    yield register

    if order_ids:
        if not EGMA_TEST_DATABASE_URL:
            pytest.fail(
                "Set EGMA_TEST_DATABASE_URL so created test orders can be removed safely."
            )
        engine = create_engine(EGMA_TEST_DATABASE_URL)
        try:
            with engine.begin() as connection:
                for order_id in order_ids:
                    connection.execute(
                        text("DELETE FROM orders WHERE order_id = :order_id"),
                        {"order_id": order_id},
                    )
        finally:
            engine.dispose()


@pytest.fixture
def created_test_order(
    egma_api_client: APIClient,
    test_data_cleanup: Callable[[str], None],
) -> dict[str, object]:
    if not EGMA_TEST_DATABASE_URL:
        pytest.fail(
            "Set EGMA_TEST_DATABASE_URL so created test orders can be removed safely."
        )

    payload = {
        "lensType": "Single Vision",
        "store": f"pytest-{uuid4().hex[:12]}",
    }
    response = egma_api_client.post("/api/orders", json=payload)
    assert response.status_code == 201, "Could not create test order"
    order = response.json()
    test_data_cleanup(order["orderId"])
    return order


@pytest.fixture
def temporary_admin_user() -> Generator[dict[str, object], None, None]:
    if not EGMA_TEST_DATABASE_URL:
        pytest.fail(
            "Set EGMA_TEST_DATABASE_URL so temporary test admin accounts can be cleaned up."
        )

    username = f"pytest-admin-{uuid4().hex[:10]}"
    initial_password = f"TempPass-{uuid4().hex[:8]}"
    password_hash = PasswordHash.recommended().hash(initial_password)
    engine = create_engine(EGMA_TEST_DATABASE_URL)

    with engine.begin() as connection:
        admin_id = connection.execute(
            text(
                """
                INSERT INTO admin_users (username, password_hash, is_active, created_at)
                VALUES (:username, :password_hash, true, :created_at)
                RETURNING id
                """
            ),
            {
                "username": username,
                "password_hash": password_hash,
                "created_at": datetime.now(timezone.utc),
            },
        ).scalar_one()

    def create_reset_token(*, expires_in_minutes: int = 15) -> str:
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        now = datetime.now(timezone.utc)
        with engine.begin() as connection:
            connection.execute(
                text(
                    """
                    INSERT INTO password_reset_tokens
                        (admin_id, token_hash, expires_at, used_at, created_at)
                    VALUES
                        (:admin_id, :token_hash, :expires_at, NULL, :created_at)
                    """
                ),
                {
                    "admin_id": admin_id,
                    "token_hash": token_hash,
                    "expires_at": now + timedelta(minutes=expires_in_minutes),
                    "created_at": now,
                },
            )
        return raw_token

    def active_reset_token_hashes() -> list[str]:
        with engine.connect() as connection:
            rows = connection.execute(
                text(
                    """
                    SELECT token_hash
                    FROM password_reset_tokens
                    WHERE admin_id = :admin_id AND used_at IS NULL
                    ORDER BY id ASC
                    """
                ),
                {"admin_id": admin_id},
            ).scalars().all()
        return list(rows)

    def set_whatsapp_number(whatsapp_number: str | None = None) -> str | None:
        if whatsapp_number is None:
            whatsapp_number = f"+1555{uuid4().int % 10_000_000:07d}"
        with engine.begin() as connection:
            connection.execute(
                text(
                    """
                    UPDATE admin_users
                    SET whatsapp_number = :whatsapp_number
                    WHERE id = :admin_id
                    """
                ),
                {"admin_id": admin_id, "whatsapp_number": whatsapp_number},
            )
        return whatsapp_number

    try:
        yield {
            "id": admin_id,
            "username": username,
            "password": initial_password,
            "create_reset_token": create_reset_token,
            "active_reset_token_hashes": active_reset_token_hashes,
            "set_whatsapp_number": set_whatsapp_number,
        }
    finally:
        try:
            with engine.begin() as connection:
                connection.execute(
                    text("DELETE FROM admin_users WHERE id = :admin_id"),
                    {"admin_id": admin_id},
                )
        finally:
            engine.dispose()
