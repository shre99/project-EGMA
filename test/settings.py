import os


EGMA_BASE_URL = os.getenv("EGMA_BASE_URL", "http://localhost:3000").rstrip("/")
EGMA_API_BASE_URL = os.getenv("EGMA_API_BASE_URL", "http://localhost:8000").rstrip("/")
EGMA_ADMIN_USERNAME = os.getenv("EGMA_ADMIN_USERNAME", "")
EGMA_ADMIN_PASSWORD = os.getenv("EGMA_ADMIN_PASSWORD", "")
EGMA_TEST_WHATSAPP_NUMBER = os.getenv("EGMA_TEST_WHATSAPP_NUMBER", "+919876543210").strip()
EGMA_TEST_DATABASE_URL = os.getenv("EGMA_TEST_DATABASE_URL", os.getenv("DATABASE_URL", ""))
API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "https://jsonplaceholder.typicode.com",
).rstrip("/")
PLAYWRIGHT_HEADLESS = os.getenv("PLAYWRIGHT_HEADLESS", "false").lower() in {
    "1",
    "true",
    "yes",
}
