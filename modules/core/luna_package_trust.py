"""Package trust policy: HMAC-SHA256 signatures + origin pinning (system #6).

Covers the audit gap for system 6 (security_governance):
"سياسة ثقة حزم/إضافات كاملة (تواقيع + أصل الحزمة)" — فيما يخص الحزم وتحديثاتها؛
حراسة الإضافات عند التحميل مغطاة في modules/core/loky_plugin_guard.py.

Trust model (صادق ومحدد):
- keyed authentication now: HMAC-SHA256 over the canonical manifest, verified
  with locally provisioned verification keys (key_id → key) and key rotation;
- origin pinning: the manifest origin must be explicitly allowed, and when an
  origin→key_id binding is configured the signature must use that exact key;
- supply-chain hygiene: published_at freshness window and a rollback floor;
- asymmetric signatures (ed25519) need a crypto dependency and remain the
  documented follow-up; until then, anything unsigned or key-unknown is denied;
- fail-closed and bounded — same culture as outbound_guard and plugin_guard.
File integrity is delegated to plugin_guard.verify_package (SHA-256 digests
pinned in the manifest) so there is a single digest implementation.
"""

import hmac
import json
import time
from dataclasses import dataclass
from typing import Any, Mapping

from modules.core.loky_plugin_guard import GuardConfig, verify_package

_MAX_CANONICAL_BYTES = 262_144
_HEX_DIGITS = frozenset("0123456789abcdef")


@dataclass(frozen=True)
class TrustConfig:
    """سياسة الثقة: أصول مسموحة، مفاتيح تحقق، ربط أصل→مفتاح، وحدود طزاجة."""

    allowed_origins: frozenset[str]
    verification_keys: Mapping[str, bytes]
    origin_key_binding: Mapping[str, str] | None = None
    max_age_seconds: int = 0
    min_published_at: int = 0
    max_package_files: int = 256
    max_package_bytes: int = 26_214_400


@dataclass(frozen=True)
class TrustDecision:
    allowed: bool
    reasons: tuple[str, ...]
    key_id: str | None = None


def canonical_manifest_bytes(manifest: Mapping[str, Any]) -> bytes:
    """التمثيل القياسي للرقيعة بلا حقل التوقيع — ترتيب مفاتيح ثابت وفواصل مضغوطة."""
    payload = {key: value for key, value in manifest.items() if key != "signature"}
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    data = encoded.encode("utf-8")
    if len(data) > _MAX_CANONICAL_BYTES:
        raise ValueError("manifest_too_large")
    return data


def sign_manifest(manifest: Mapping[str, Any], *, key_id: str, key: bytes) -> dict[str, Any]:
    """يوقع نسخة من الرقيعة بتوقيع HMAC-SHA256 قياسي — لا يعدل الأصل."""
    if not isinstance(key_id, str) or not key_id or len(key_id) > 64:
        raise ValueError("key_id_invalid")
    if isinstance(key, str):
        key = key.encode("utf-8")
    if not isinstance(key, (bytes, bytearray)) or len(key) < 16:
        raise ValueError("key_too_short")
    signed = dict(manifest)
    signature = hmac.new(bytes(key), canonical_manifest_bytes(signed), "sha256").hexdigest()
    signed["signature"] = {"key_id": key_id, "value": signature, "algorithm": "hmac-sha256"}
    return signed


def _valid_hex64(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(c in _HEX_DIGITS for c in value)


def verify_trust(manifest: Any, config: TrustConfig, *, now: float | None = None) -> TrustDecision:
    """يتحقق من الأصل والطزاجة والتوقيع — أي شرط يفشل يرفض الرقيعة مغلقًا."""
    if not isinstance(manifest, dict):
        return TrustDecision(False, ("manifest_not_object",))

    origin = manifest.get("origin")
    if not isinstance(origin, str) or not origin or len(origin) > 200:
        return TrustDecision(False, ("invalid_field:origin",))
    if origin not in config.allowed_origins:
        return TrustDecision(False, ("origin_untrusted",))

    reasons: list[str] = []
    published_at = manifest.get("published_at")
    if isinstance(published_at, bool) or not isinstance(published_at, int):
        reasons.append("invalid_field:published_at")
    else:
        current = time.time() if now is None else float(now)
        if config.max_age_seconds > 0 and current - published_at > config.max_age_seconds:
            reasons.append("manifest_expired")
        if config.min_published_at > 0 and published_at < config.min_published_at:
            reasons.append("manifest_rollback")

    signature = manifest.get("signature")
    if not isinstance(signature, dict):
        return TrustDecision(False, tuple(reasons + ["signature_missing"]))
    key_id = signature.get("key_id")
    value = signature.get("value")
    if not isinstance(key_id, str) or not key_id or len(key_id) > 64:
        reasons.append("signature_key_id_invalid")
    if not _valid_hex64(value):
        reasons.append("signature_format_invalid")
    if reasons:
        return TrustDecision(False, tuple(reasons))

    key = config.verification_keys.get(key_id)
    if key is None:
        return TrustDecision(False, ("unknown_key_id",))
    binding = config.origin_key_binding or {}
    if binding and binding.get(origin) != key_id:
        return TrustDecision(False, ("origin_key_mismatch",))

    try:
        expected = hmac.new(bytes(key), canonical_manifest_bytes(manifest), "sha256").hexdigest()
    except ValueError as error:
        return TrustDecision(False, (str(error),))
    if not hmac.compare_digest(expected, value):
        return TrustDecision(False, ("signature_invalid",))

    return TrustDecision(True, ("ok",), key_id)


def verify_files(files: Mapping[str, bytes], manifest: Mapping[str, Any], config: TrustConfig) -> tuple[bool, tuple[str, ...]]:
    """يفوض فحص بصمات الملفات لحراسة الإضافات (تنفيذ وحيد للبصمات)."""
    guard_config = GuardConfig(
        max_package_files=config.max_package_files,
        max_package_bytes=config.max_package_bytes,
    )
    decision = verify_package(files, manifest, guard_config)
    return decision.allowed, decision.reasons


__all__ = [
    "TrustConfig",
    "TrustDecision",
    "canonical_manifest_bytes",
    "sign_manifest",
    "verify_trust",
    "verify_files",
]

