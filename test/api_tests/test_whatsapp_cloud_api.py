import os
from pathlib import Path
import sys

import pytest
import requests

BACKEND_DIR = str(Path(__file__).resolve().parents[2] / "backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://unused:unused@localhost:5432/unused")

from app import whatsapp  # noqa: E402


def test_normalize_whatsapp_number_strips_separators():
    assert whatsapp.normalize_whatsapp_number("+91 98765-43210") == "+919876543210"


@pytest.mark.parametrize("raw", ["9876543210", "+012345678", "+123", "not-a-number"])
def test_normalize_whatsapp_number_rejects_invalid_formats(raw):
    with pytest.raises(ValueError):
        whatsapp.normalize_whatsapp_number(raw)


def test_build_whatsapp_text_payload_uses_digits_and_body(monkeypatch):
    monkeypatch.setattr(whatsapp, "WHATSAPP_TEMPLATE_NAME", "")

    payload = whatsapp.build_whatsapp_message_payload(
        recipient_e164="+919876543210",
        username="admin",
        reset_url="http://localhost:3000/login.html?reset_token=tok123",
        raw_token="tok123",
        ttl_minutes=15,
    )

    assert payload["messaging_product"] == "whatsapp"
    assert payload["to"] == "919876543210"
    assert payload["type"] == "text"
    assert "tok123" in payload["text"]["body"]


def test_build_whatsapp_template_payload_uses_template_name(monkeypatch):
    monkeypatch.setattr(whatsapp, "WHATSAPP_TEMPLATE_NAME", "egma_password_reset")
    monkeypatch.setattr(whatsapp, "WHATSAPP_TEMPLATE_LANG", "en_US")

    payload = whatsapp.build_whatsapp_message_payload(
        recipient_e164="+919876543210",
        username="admin",
        reset_url="http://localhost:3000/login.html?reset_token=tok123",
        raw_token="tok123",
        ttl_minutes=15,
    )

    assert payload["type"] == "template"
    assert payload["template"]["name"] == "egma_password_reset"
    assert payload["template"]["components"][0]["parameters"][0]["text"] == "tok123"


def test_send_whatsapp_reset_message_posts_to_meta_graph_api(monkeypatch):
    captured = {}

    class DummyResponse:
        ok = True
        status_code = 200

    def fake_post(url, json, headers, timeout):
        captured["url"] = url
        captured["json"] = json
        captured["headers"] = headers
        captured["timeout"] = timeout
        return DummyResponse()

    monkeypatch.setattr(whatsapp, "WHATSAPP_ACCESS_TOKEN", "meta-test-token")
    monkeypatch.setattr(whatsapp, "WHATSAPP_PHONE_NUMBER_ID", "1234567890")
    monkeypatch.setattr(whatsapp, "WHATSAPP_API_VERSION", "v22.0")
    monkeypatch.setattr(whatsapp, "WHATSAPP_TEMPLATE_NAME", "")
    monkeypatch.setattr(whatsapp.requests, "post", fake_post)

    sent = whatsapp.send_whatsapp_reset_message(
        recipient_e164="+919876543210",
        username="admin",
        reset_url="http://localhost:3000/login.html?reset_token=tok123",
        raw_token="tok123",
        ttl_minutes=15,
    )

    assert sent is True
    assert captured["url"] == "https://graph.facebook.com/v22.0/1234567890/messages"
    assert captured["headers"]["Authorization"] == "Bearer meta-test-token"
    assert captured["json"]["to"] == "919876543210"
    assert captured["timeout"] == 10


def test_send_whatsapp_reset_message_returns_false_on_network_error(monkeypatch):
    def failing_post(*args, **kwargs):
        raise requests.Timeout("timed out")

    monkeypatch.setattr(whatsapp, "WHATSAPP_ACCESS_TOKEN", "meta-test-token")
    monkeypatch.setattr(whatsapp, "WHATSAPP_PHONE_NUMBER_ID", "1234567890")
    monkeypatch.setattr(whatsapp.requests, "post", failing_post)

    sent = whatsapp.send_whatsapp_reset_message(
        recipient_e164="+919876543210",
        username="admin",
        reset_url="http://localhost:3000/login.html?reset_token=tok123",
        raw_token="tok123",
        ttl_minutes=15,
    )

    assert sent is False
