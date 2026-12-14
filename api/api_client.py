
import requests


class APIClient:

    def __init__(self, base_url, timeout=15):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()

    def get(self, endpoint, **kwargs):
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        return self.session.get(
            url, timeout=self.timeout, **kwargs
        )

    def post(self, endpoint, **kwargs):
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        return self.session.post(
            url, timeout=self.timeout, **kwargs
        )

    def put(self, endpoint, **kwargs):
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        return self.session.put(
            url, timeout=self.timeout, **kwargs
        )

    def patch(self, endpoint, **kwargs):
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        return self.session.patch(
            url, timeout=self.timeout, **kwargs
        )

    def delete(self, endpoint, **kwargs):
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        return self.session.delete(
            url, timeout=self.timeout, **kwargs
        )

    def close(self):
        self.session.close()
