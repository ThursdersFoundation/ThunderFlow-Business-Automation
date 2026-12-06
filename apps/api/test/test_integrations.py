"""Integration tests — signatures, no-op email, local storage, rule engine edge cases."""

import json

from app.core.config import settings
from app.integrations.email import send_email
from app.integrations.storage import LocalStorageBackend
from app.integrations.webhook import SIGNATURE_HEADER, sign_payload


def test_webhook_signature_is_deterministic_hmac():
    payload = {"event": "project.created", "id": 1}
    signature_a = sign_payload(payload, "secret-1")
    signature_b = sign_payload(payload, "secret-1")
    signature_other = sign_payload(payload, "secret-2")

    assert signature_a == signature_b
    assert signature_a != signature_other
    assert len(signature_a) == 64  # sha256 hex digest

    # Signature must match recomputation from the exact body bytes.
    body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    import hashlib
    import hmac

    expected = hmac.new(b"secret-1", body, hashlib.sha256).hexdigest()
    assert signature_a == expected


def test_email_noops_without_smtp_host():
    # settings.SMTP_HOST defaults to None in the test environment
    assert settings.SMTP_HOST is None
    result = send_email(to_email="anyone@example.com", subject="Hi", html="<p>Hi</p>")
    assert result["sent"] is False
    assert result["reason"] == "smtp-not-configured"


def test_local_storage_save_read_list_delete(tmp_path):
    storage = LocalStorageBackend(root=tmp_path / "storage")

    saved = storage.save("reports/2026/summary.json", b'{"ok": true}')
    assert saved.endswith("summary.json")
    assert storage.read("reports/2026/summary.json") == b'{"ok": true}'

    assert storage.list() == ["reports/2026/summary.json"]
    assert storage.list(prefix="reports") == ["reports/2026/summary.json"]

    assert storage.delete("reports/2026/summary.json") is True
    assert storage.delete("reports/2026/summary.json") is False
    assert storage.list() == []


def test_local_storage_blocks_path_traversal(tmp_path):
    from app.core.exceptions import BadRequestError

    storage = LocalStorageBackend(root=tmp_path / "storage")
    try:
        storage.read("../../etc/passwd")
        raised = False
    except BadRequestError:
        raised = True
    assert raised


def test_local_storage_missing_object_raises(tmp_path):
    from app.core.exceptions import NotFoundError

    storage = LocalStorageBackend(root=tmp_path / "storage")
    try:
        storage.read("nope.bin")
        raised = False
    except NotFoundError:
        raised = True
    assert raised


def test_webhook_signature_header_constant():
    assert SIGNATURE_HEADER == "X-ThunderFlow-Signature"


def test_payment_sandbox_when_unconfigured():
    from app.integrations.payment import check_status, create_invoice

    if settings.PAYMENT_API_URL:
        return  # real provider configured — skip sandbox assertions
    invoice = create_invoice(customer_email="buyer@example.com", amount=250.0, description="Plan")
    assert invoice["sandbox"] is True and invoice["amount"] == 250.0
    assert check_status(invoice["id"])["status"] == "sandbox"


def test_github_client_without_token_still_builds_headers():
    from app.integrations.github import GitHubClient

    client = GitHubClient(token=None)
    if settings.GITHUB_TOKEN is None:
        assert "Authorization" not in client._headers()
    else:
        assert "Authorization" in client._headers()


def test_google_auth_url_requires_client_id():
    from app.core.exceptions import IntegrationError
    from app.integrations.google import build_auth_url

    if settings.GOOGLE_CLIENT_ID:
        url = build_auth_url("https://app.example/callback")
        assert url.startswith("https://accounts.google.com")
        return
    try:
        build_auth_url("https://app.example/callback")
        raised = False
    except IntegrationError:
        raised = True
    assert raised
