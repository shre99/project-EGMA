import pytest


pytestmark = [pytest.mark.api, pytest.mark.regression]


def test_list_orders_returns_paginated_results(egma_api_client):
    response = egma_api_client.get(
        "/api/orders",
        params={"page": 2, "pageSize": 20, "sortBy": "orderId", "sortOrder": "asc"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["page"] == 2
    assert body["pageSize"] == 20
    assert body["total"] >= 500
    assert len(body["items"]) <= 20
    assert body["totalPages"] >= 1


def test_search_finds_seeded_order_case_insensitively(egma_api_client):
    response = egma_api_client.get("/api/orders", params={"search": "egma1006"})

    assert response.status_code == 200
    assert [item["orderId"] for item in response.json()["items"]] == ["EGMA1006"]


def test_status_and_lens_filters_are_applied_together(egma_api_client):
    response = egma_api_client.get(
        "/api/orders",
        params={"status": "Delivered", "lensType": "Single Vision"},
    )

    assert response.status_code == 200
    assert response.json()["items"]
    assert all(
        item["status"] == "Delivered" and item["lensType"] == "Single Vision"
        for item in response.json()["items"]
    )


def test_invalid_status_filter_is_rejected(egma_api_client):
    response = egma_api_client.get("/api/orders", params={"status": "Unknown"})

    assert response.status_code == 422


def test_order_detail_contains_status_history(egma_api_client):
    response = egma_api_client.get("/api/orders/EGMA1001")

    assert response.status_code == 200
    body = response.json()
    assert body["orderId"] == "EGMA1001"
    assert body["statusHistory"]
    assert body["statusHistory"][0]["newStatus"] in {
        "New", "Processing", "Dispatched", "Delivered", "Cancelled"
    }


def test_unknown_order_returns_not_found(egma_api_client):
    response = egma_api_client.get("/api/orders/EGMA-NOT-FOUND")

    assert response.status_code == 404


def test_admin_can_create_order(created_test_order):
    assert created_test_order["orderId"].startswith("EGMA")
    assert created_test_order["status"] == "New"
    assert created_test_order["store"].startswith("pytest-")


@pytest.mark.parametrize(
    "payload",
    [
        {"store": "pytest-missing-lens"},
        {"lensType": "Unknown", "store": "pytest-invalid-lens"},
        {"lensType": "Single Vision", "store": ""},
    ],
)
def test_create_order_rejects_invalid_payloads(egma_api_client, payload):
    response = egma_api_client.post("/api/orders", json=payload)

    assert response.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"store": None},
        {"lensType": "Unknown"},
    ],
)
def test_update_order_rejects_invalid_payloads(egma_api_client, created_test_order, payload):
    response = egma_api_client.patch(
        f"/api/orders/{created_test_order['orderId']}",
        json=payload,
    )

    assert response.status_code == 422


def test_status_update_rejects_unknown_status(egma_api_client, created_test_order):
    response = egma_api_client.patch(
        f"/api/orders/{created_test_order['orderId']}/status",
        json={"status": "Unknown"},
    )

    assert response.status_code == 422


def test_reapplying_current_status_does_not_duplicate_history(
    egma_api_client,
    created_test_order,
):
    order_id = created_test_order["orderId"]
    response = egma_api_client.patch(
        f"/api/orders/{order_id}/status",
        json={"status": "New"},
    )
    detail = egma_api_client.get(f"/api/orders/{order_id}")

    assert response.status_code == 200
    assert response.json()["status"] == "New"
    assert len(detail.json()["statusHistory"]) == 1


def test_updating_unknown_order_returns_not_found(egma_api_client):
    response = egma_api_client.patch(
        "/api/orders/EGMA-NOT-FOUND",
        json={"store": "pytest-store"},
    )

    assert response.status_code == 404


def test_admin_can_update_order_fields(egma_api_client, created_test_order):
    response = egma_api_client.patch(
        f"/api/orders/{created_test_order['orderId']}",
        json={"lensType": "Progressive", "store": "pytest-updated-store"},
    )

    assert response.status_code == 200
    assert response.json()["lensType"] == "Progressive"
    assert response.json()["store"] == "pytest-updated-store"


def test_admin_can_change_status_and_audit_it(egma_api_client, created_test_order):
    order_id = created_test_order["orderId"]
    response = egma_api_client.patch(
        f"/api/orders/{order_id}/status",
        json={"status": "Processing"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Processing"

    detail = egma_api_client.get(f"/api/orders/{order_id}")
    history = detail.json()["statusHistory"]
    assert history[-1]["oldStatus"] == "New"
    assert history[-1]["newStatus"] == "Processing"


def test_page_size_over_limit_is_rejected(egma_api_client):
    response = egma_api_client.get("/api/orders", params={"pageSize": 101})

    assert response.status_code == 422


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"pageSize": 0},
        {"sortBy": "invalidField"},
        {"sortOrder": "sideways"},
    ],
)
def test_invalid_list_query_parameters_are_rejected(egma_api_client, params):
    response = egma_api_client.get("/api/orders", params=params)

    assert response.status_code == 422


def test_out_of_range_page_returns_empty_items(egma_api_client):
    response = egma_api_client.get("/api/orders", params={"page": 9999, "pageSize": 10})

    assert response.status_code == 200
    body = response.json()
    assert body["items"] == []
    assert body["page"] == 9999
    assert body["total"] >= 500


def test_sort_by_order_id_descending_orders_newest_first(egma_api_client):
    response = egma_api_client.get(
        "/api/orders",
        params={"page": 1, "pageSize": 5, "sortBy": "orderId", "sortOrder": "desc"},
    )

    assert response.status_code == 200
    order_ids = [item["orderId"] for item in response.json()["items"]]
    assert len(order_ids) == 5
    assert "EGMA1001" not in order_ids


def test_search_escapes_sql_like_wildcards(egma_api_client):
    response = egma_api_client.get("/api/orders", params={"search": "%"})

    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["total"] == 0


def test_state_changing_order_requests_require_valid_csrf_token(
    egma_api_client,
    created_test_order,
):
    original_csrf = egma_api_client.session.headers.pop("X-CSRF-Token", None)
    try:
        missing_csrf = egma_api_client.post(
            "/api/orders",
            json={"lensType": "Single Vision", "store": "pytest-no-csrf"},
        )
        assert missing_csrf.status_code == 403

        egma_api_client.session.headers["X-CSRF-Token"] = "invalid-csrf-token"
        bad_csrf = egma_api_client.patch(
            f"/api/orders/{created_test_order['orderId']}/status",
            json={"status": "Processing"},
        )
        assert bad_csrf.status_code == 403
    finally:
        if original_csrf is not None:
            egma_api_client.session.headers["X-CSRF-Token"] = original_csrf


def test_create_order_rejects_whitespace_only_store(
    egma_api_client,
    test_data_cleanup,
):
    response = egma_api_client.post(
        "/api/orders",
        json={"lensType": "Single Vision", "store": "   "},
    )
    if response.status_code == 201:
        test_data_cleanup(response.json()["orderId"])

    assert response.status_code == 422


def test_update_order_rejects_whitespace_only_store(
    egma_api_client,
    created_test_order,
):
    response = egma_api_client.patch(
        f"/api/orders/{created_test_order['orderId']}",
        json={"store": "   "},
    )

    assert response.status_code == 422
