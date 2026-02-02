from __future__ import annotations

import base64
import hashlib
import hmac
import json
from django.conf import settings


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("utf-8").rstrip("=")


def _b64url_decode(s: str) -> bytes:
    pad = "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode((s + pad).encode("utf-8"))


def make_signed_payload(data: dict) -> tuple[str, str]:
    """Returns (payload_b64, signature_b64)."""
    raw = json.dumps(data, separators=(",", ":"), sort_keys=True).encode("utf-8")
    payload = _b64url_encode(raw)
    sig_raw = hmac.new(settings.SECRET_KEY.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).digest()
    sig = _b64url_encode(sig_raw)
    return payload, sig


def verify_signed_payload(payload: str, sig: str) -> dict | None:
    expected_raw = hmac.new(settings.SECRET_KEY.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).digest()
    expected = _b64url_encode(expected_raw)
    if not hmac.compare_digest(expected, sig):
        return None
    try:
        raw = _b64url_decode(payload)
        return json.loads(raw.decode("utf-8"))
    except Exception:
        return None
