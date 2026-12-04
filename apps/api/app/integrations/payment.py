"""Payment integration — invoice creation against a sandbox/HTTP provider.

The provider URL comes from ``PAYMENT_API_URL``. When it is unset the
client returns a deterministic sandbox response so local development and
demos keep working; this is clearly marked and must be pointed at a real
gateway before processing money.
"""

import uuid

import httpx

from app.core.config import settings
from app.core.exceptions import IntegrationError
from app.core.logging import get_logger

logger = get_logger("thunderflow.integrations.payment")


def create_invoice(*, customer_email: str, amount: float, currency: str = "USD",
                   description: str = "") -> dict:
    """Create an invoice; returns provider payload or a sandbox simulation."""
    if not settings.PAYMENT_API_URL:
        invoice_id = f"sandbox-{uuid.uuid4().hex[:12]}"
        logger.info("PAYMENT_API_URL unset — sandbox invoice %s for %s", invoice_id, customer_email)
        return {
            "id": invoice_id,
            "status": "sandbox",
            "amount": amount,
            "currency": currency,
            "customer_email": customer_email,
            "description": description,
            "sandbox": True,
        }

    try:
        response = httpx.post(
            f"{settings.PAYMENT_API_URL.rstrip('/')}/invoices",
            json={
                "customer_email": customer_email,
                "amount": amount,
                "currency": currency,
                "description": description,
            },
            timeout=15.0,
        )
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as exc:
        raise IntegrationError(f"Payment provider request failed: {exc}") from exc


def check_status(invoice_id: str) -> dict:
    """Poll invoice status from the provider."""
    if not settings.PAYMENT_API_URL:
        return {"id": invoice_id, "status": "sandbox", "sandbox": True}
    try:
        response = httpx.get(
            f"{settings.PAYMENT_API_URL.rstrip('/')}/invoices/{invoice_id}", timeout=15.0
        )
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as exc:
        raise IntegrationError(f"Payment status lookup failed: {exc}") from exc
