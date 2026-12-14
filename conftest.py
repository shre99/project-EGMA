
import pytest
from api.api_client import APIClient
from test.settings import API_BASE_URL


@pytest.fixture(scope="session")
def api_client():
    client = APIClient(base_url=API_BASE_URL, timeout=15)

    yield client

    client.close()
