"""Webhook integration — signed outbound HTTP POSTs with retries."""

import hashlib
import hmac
import json
import time

import httpx

from app.core.config import settings
from app.core.exceptions import IntegrationError
from app.core.logging import get_logger

logger = get_logger("thunderflow.integrations.webhook")

SIGNATURE_HEADER = "X-ThunderFlow-Signature"


def sign_payload(payload: dict, secret: str) -> str:
    """HMAC-SHA256 signature over the exact JSON body bytes."""
    body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def send_webhook(url: str, payload: dict, *, secret: str | None = None,
                 max_attempts: int = 3) -> dict:
    """POST a signed webhook with exponential backoff."""
    secret = secret or settings.WEBHOOK_SECRET
    body = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    signature = sign_payload(payload, secret)
    headers = {
        "Content-Type": "application/json",
        SIGNATURE_HEADER: signature,
    }

    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            response = httpx.post(url, content=body, headers=headers, timeout=10.0)
            if response.is_success:
                logger.info("Webhook delivered to %s (attempt %d)", url, attempt)
                return {"delivered": True, "status_code": response.status_code, "attempt": attempt}
            last_error = httpx.HTTPStatusError(
                f"HTTP {response.status_code}", request=response.request, response=response
            )
        except httpx.HTTPError as exc:
            last_error = exc
        if attempt < max_attempts:
            time.sleep(0.5 * 2 ** (attempt - 1))

    logger.error("Webhook to %s failed after %d attempts: %s", url, max_attempts, last_error)
    raise IntegrationError(f"Webhook delivery to {url} failed", details={"attempts": max_attempts})
