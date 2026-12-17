"""اختبارات سياسة ثقة الحزم (النظام 6): توقيع، ربط أصل، طزاجة، وبصمات ملفات."""

import hashlib

import pytest

from modules.core.luna_package_trust import (
    TrustConfig,
    canonical_manifest_bytes,
    sign_manifest,
    verify_files,
    verify_trust,
)

_KEY = b"unit-test-key-2026" + b"0" * 16
_KEY_ID = "key-2026-12"
_ORIGIN = "vendor-x"


def _manifest(**overrides):
    base = {
        "name": "update.bundle",
        "version": "1.0.0",
        "origin": _ORIGIN,
        "published_at": 1_000_000,
        "integrity": {
            "algorithm": "sha256",
            "files": {"payload.bin": hashlib.sha256(b"payload-bytes").hexdigest()},
        },
    }
    base.update(overrides)
    return base


def _config(**overrides):
    defaults = dict(
        allowed_origins=frozenset({_ORIGIN}),
        verification_keys={_KEY_ID: _KEY},
        origin_key_binding={_ORIGIN: _KEY_ID},
        max_age_seconds=3_600,
    )
    defaults.update(overrides)
    return TrustConfig(**defaults)


def _signed(**overrides):
    return sign_manifest(_manifest(**overrides), key_id=_KEY_ID, key=_KEY)


def test_sign_and_verify_roundtrip_is_deterministic():
    first = _signed()
    second = sign_manifest(_manifest(), key_id=_KEY_ID, key=_KEY)
    assert first["signature"]["value"] == second["signature"]["value"]
    decision = verify_trust(first, _config(), now=1_000_100)
    assert decision.allowed is True
    assert decision.key_id == _KEY_ID
    assert decision.reasons == ("ok",)


def test_canonical_excludes_signature_and_is_stable():
    manifest = _manifest()
    signed = sign_manifest(manifest, key_id=_KEY_ID, key=_KEY)
    assert canonical_manifest_bytes(signed) == canonical_manifest_bytes(manifest)


def test_content_tampering_breaks_signature():
    """عبث الحقول التي تجتاز فحص الأصل يكسر التوقيع (عبث الأصل نفسه يُرفض قبلها)."""
    signed = _signed()
    for mutation in (
        {"version": "9.9.9"},
        {"published_at": 1_000_001},
    ):
        tampered = dict(signed)
        tampered.update(mutation)
        decision = verify_trust(tampered, _config(), now=1_000_100)
        assert decision.allowed is False
        assert "signature_invalid" in decision.reasons


def test_wrong_verification_key_is_denied():
    decision = verify_trust(_signed(), _config(verification_keys={_KEY_ID: b"another-key-99999999999"}), now=1_000_100)
    assert decision.allowed is False
    assert decision.reasons == ("signature_invalid",)


def test_unknown_key_id_is_denied():
    decision = verify_trust(
        sign_manifest(_manifest(), key_id="ghost-key", key=_KEY),
        _config(),
        now=1_000_100,
    )
    assert decision.allowed is False
    assert decision.reasons == ("unknown_key_id",)


def test_untrusted_origin_is_denied_before_signature():
    decision = verify_trust(
        _signed(origin="shadow-vendor"),
        _config(),
        now=1_000_100,
    )
    assert decision.allowed is False
    assert decision.reasons == ("origin_untrusted",)


def test_origin_key_binding_is_enforced():
    signed = sign_manifest(_manifest(), key_id=_KEY_ID, key=_KEY)
    decision = verify_trust(
        signed,
        _config(origin_key_binding={_ORIGIN: "other-key-id"}),
        now=1_000_100,
    )
    assert decision.allowed is False
    assert decision.reasons == ("origin_key_mismatch",)


def test_freshness_and_rollback_windows():
    decision = verify_trust(_signed(), _config(), now=1_000_000 + 3_601)
    assert decision.allowed is False
    assert "manifest_expired" in decision.reasons

    decision = verify_trust(
        _signed(),
        _config(max_age_seconds=0, min_published_at=1_000_001),
        now=1_000_100,
    )
    assert decision.allowed is False
    assert "manifest_rollback" in decision.reasons


def test_missing_or_malformed_signature_is_denied():
    decision = verify_trust(_manifest(), _config(), now=1_000_100)
    assert decision.allowed is False
    assert "signature_missing" in decision.reasons

    signed = _signed()
    signed["signature"]["value"] = "zz" * 32
    decision = verify_trust(signed, _config(), now=1_000_100)
    assert "signature_format_invalid" in decision.reasons

    signed = _signed()
    signed["signature"]["key_id"] = ""
    decision = verify_trust(signed, _config(), now=1_000_100)
    assert "signature_key_id_invalid" in decision.reasons


def test_non_object_manifest_is_denied():
    assert verify_trust("nope", _config()).reasons == ("manifest_not_object",)


def test_file_integrity_delegates_to_plugin_guard():
    files = {"payload.bin": b"payload-bytes"}
    signed = _signed()
    allowed, reasons = verify_files(files, signed, _config())
    assert allowed is True and reasons == ("ok",)

    allowed, reasons = verify_files({"payload.bin": b"tampered"}, signed, _config())
    assert allowed is False
    assert "digest_mismatch:payload.bin" in reasons


def test_signing_rejects_weak_inputs():
    with pytest.raises(ValueError):
        sign_manifest(_manifest(), key_id="", key=_KEY)
    with pytest.raises(ValueError):
        sign_manifest(_manifest(), key_id=_KEY_ID, key=b"short")

