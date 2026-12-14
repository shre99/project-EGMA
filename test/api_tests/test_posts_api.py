
import pytest


pytestmark = pytest.mark.api


def test_get_post(api_client):

    response = api_client.get("/posts/1")

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["userId"] == 1
    assert response_data["id"] == 1
    assert isinstance(response_data["title"], str)


def test_get_all_posts(api_client):

    response = api_client.get("/posts")

    assert response.status_code == 200

    posts = response.json()

    assert isinstance(posts, list)
    assert len(posts) == 100


def test_create_post(api_client):

    payload = {
        "title": "Learning Pytest",
        "body": "Building an API automation framework",
        "userId": 1
    }

    response = api_client.post("/posts", json=payload)

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["title"] == payload["title"]
    assert response_data["body"] == payload["body"]
    assert response_data["userId"] == payload["userId"]
    assert "id" in response_data
