import logging
import re

import requests

from app.config import (
    WHATSAPP_ACCESS_TOKEN,
    WHATSAPP_API_VERSION,
    WHATSAPP_PHONE_NUMBER_ID,
    WHATSAPP_TEMPLATE_LANG,
    WHATSAPP_TEMPLATE_NAME,
)


whatsapp_logger = logging.getLogger("uvicorn.error")
E164_PATTERN = re.compile(r"^\+[1-9]\d{7,14}$")


def normalize_whatsapp_number(raw_number: str) -> str:
    cleaned = re.sub(r"[\s().-]+", "", raw_number.strip())
    if not E164_PATTERN.fullmatch(cleaned):
        raise ValueError(
            "WhatsApp number must use international E.164 format (e.g. +919876543210)"
        )
    return cleaned


def is_whatsapp_configured() -> bool:
    return bool(WHATSAPP_ACCESS_TOKEN and WHATSAPP_PHONE_NUMBER_ID)


def build_whatsapp_message_payload(
    recipient_e164: str,
    username: str,
    reset_url: str,
    raw_token: str,
    ttl_minutes: int,
) -> dict[str, object]:
    recipient_digits = recipient_e164.lstrip("+")
    if WHATSAPP_TEMPLATE_NAME:
        return {
            "messaging_product": "whatsapp",
            "to": recipient_digits,
            "type": "template",
            "template": {
                "name": WHATSAPP_TEMPLATE_NAME,
                "language": {"code": WHATSAPP_TEMPLATE_LANG},
                "components": [
                    {
                        "type": "body",
                        "parameters": [
                            {"type": "text", "text": raw_token},
                        ],
                    }
                ],
            },
        }

    return {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": recipient_digits,
        "type": "text",
        "text": {
            "preview_url": False,
            "body": (
                f"EGMA password reset requested for '{username}'.\n"
                f"Open this link within {ttl_minutes} minutes:\n{reset_url}\n\n"
                f"Or paste reset token: {raw_token}"
            ),
        },
    }


def send_whatsapp_reset_message(
    recipient_e164: str,
    username: str,
    reset_url: str,
    raw_token: str,
    ttl_minutes: int,
) -> bool:
    if not is_whatsapp_configured():
        return False

    endpoint = (
        f"https://graph.facebook.com/{WHATSAPP_API_VERSION}/"
        f"{WHATSAPP_PHONE_NUMBER_ID}/messages"
    )
    payload = build_whatsapp_message_payload(
        recipient_e164=recipient_e164,
        username=username,
        reset_url=reset_url,
        raw_token=raw_token,
        ttl_minutes=ttl_minutes,
    )
    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }

    try:
        response = requests.post(endpoint, json=payload, headers=headers, timeout=10)
    except requests.RequestException as error:
        whatsapp_logger.warning(
            "Meta WhatsApp Cloud API request failed for admin '%s': %s",
            username,
            type(error).__name__,
        )
        return False

    if response.ok:
        whatsapp_logger.info(
            "EGMA password reset dispatched via Meta WhatsApp Cloud API for admin '%s'",
            username,
        )
        return True

    whatsapp_logger.warning(
        "Meta WhatsApp Cloud API returned status %s for admin '%s'",
        response.status_code,
        username,
    )
    return False
