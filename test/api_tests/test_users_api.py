
import pytest


pytestmark = pytest.mark.api


def test_get_all_users(api_client):

    response = api_client.get("/users")

    assert response.status_code == 200

    users = response.json()

    assert len(users) == 10
    assert isinstance(users, list)


def test_get_user_by_id(api_client):

    response = api_client.get("/users/1")

    assert response.status_code == 200

    user = response.json()

    assert user["id"] == 1
    assert user["name"] == "Leanne Graham"
    assert user["username"] == "Bret"


def test_get_user_email(api_client):

    response = api_client.get("/users/1")

    assert response.status_code == 200

    user = response.json()

    assert "@" in user["email"]


def test_get_non_existing_user(api_client):

    response = api_client.get("/users/999")

    assert response.status_code == 404


def test_create_user(api_client):

    payload = {
        "name": "Shreyas",
        "username": "shreyas123",
        "email": "shreyas@example.com"
    }

    response = api_client.post("/users", json=payload)

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["name"] == payload["name"]
    assert response_data["username"] == payload["username"]
    assert response_data["email"] == payload["email"]
    assert "id" in response_data
