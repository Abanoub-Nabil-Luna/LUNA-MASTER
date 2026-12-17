"""اختبارات خزنة DPAPI (النظام 6): الإطار، الفشل المغلق، الحدود، والمخزن المسماى."""

import pytest

from modules.core.luna_dpapi_vault import (
    DpapiError,
    SecretVault,
    is_supported,
    protect,
    protect_text,
    unprotect,
    unprotect_text,
)


class FakeDpapiBackend:
    """خلفية مزيفة حتمية: تحويل XOR بمفتاح مشتق من الـ entropy مع ترويسة."""

    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail

    def protect(self, data: bytes, entropy: bytes | None) -> bytes:
        if self.fail:
            raise DpapiError("crypt_protect_failed")
        key = 0x5A ^ (entropy[0] if entropy else 0)
        marker = bytes([1 if entropy else 0, key])
        return b"FAKE" + marker + bytes(b ^ key for b in data)

    def unprotect(self, blob: bytes, entropy: bytes | None) -> bytes:
        if self.fail:
            raise DpapiError("crypt_unprotect_failed")
        if len(blob) < 6 or blob[:4] != b"FAKE":
            raise DpapiError("crypt_unprotect_failed")
        has_entropy, key = blob[4], blob[5]
        expected_key = 0x5A ^ (entropy[0] if entropy else 0)
        if bool(has_entropy) != bool(entropy) or key != expected_key:
            raise DpapiError("entropy_mismatch")
        return bytes(b ^ key for b in blob[6:])


def test_roundtrip_with_fake_backend_keeps_framing():
    blob = protect(b"top-secret", backend=FakeDpapiBackend())
    assert blob[:4] == b"LVDV"
    assert blob[4] == 1
    assert unprotect(blob, backend=FakeDpapiBackend()) == b"top-secret"


def test_text_helpers_roundtrip():
    token = protect_text("سر-عربي-123", backend=FakeDpapiBackend())
    assert unprotect_text(token, backend=FakeDpapiBackend()) == "سر-عربي-123"


def test_entropy_binding_is_enforced():
    blob = protect(b"data", entropy=b"k", backend=FakeDpapiBackend())
    with pytest.raises(DpapiError) as wrong_entropy:
        unprotect(blob, entropy=b"z", backend=FakeDpapiBackend())
    assert wrong_entropy.value.reason == "entropy_mismatch"
    with pytest.raises(DpapiError) as missing_entropy:
        unprotect(blob, backend=FakeDpapiBackend())
    assert missing_entropy.value.reason == "entropy_mismatch"
    assert unprotect(blob, entropy=b"k", backend=FakeDpapiBackend()) == b"data"


def test_backend_failure_fails_closed():
    failing = FakeDpapiBackend(fail=True)
    with pytest.raises(DpapiError) as protect_error:
        protect(b"x", backend=failing)
    assert protect_error.value.reason == "crypt_protect_failed"
    with pytest.raises(DpapiError) as unprotect_error:
        unprotect(b"LVDV\x01garbage", backend=failing)
    assert unprotect_error.value.reason == "crypt_unprotect_failed"


def test_unsupported_platform_never_falls_back(monkeypatch):
    from modules.core import luna_dpapi_vault as vault_module

    monkeypatch.setattr(vault_module, "_resolve_backend", lambda backend=None: None)
    with pytest.raises(DpapiError) as error:
        protect(b"x")
    assert error.value.reason == "not_windows"
    with pytest.raises(DpapiError) as error:
        unprotect(b"LVDV\x01payload")
    assert error.value.reason == "not_windows"


def test_blob_tampering_is_rejected():
    backend = FakeDpapiBackend()
    blob = protect(b"data", backend=backend)
    with pytest.raises(DpapiError):
        unprotect(b"XXXX" + blob[4:], backend=backend)
    with pytest.raises(DpapiError) as version_error:
        unprotect(b"LVDV\x09" + blob[5:], backend=backend)
    assert version_error.value.reason == "blob_version_unsupported"
    with pytest.raises(DpapiError):
        unprotect(b"LVDV", backend=backend)
    with pytest.raises(DpapiError) as text_error:
        unprotect_text("not-base64!!", backend=backend)
    assert text_error.value.reason == "blob_invalid"


def test_size_and_type_limits():
    with pytest.raises(DpapiError) as size_error:
        protect(b"x" * 1_048_577, backend=FakeDpapiBackend())
    assert size_error.value.reason == "secret_invalid"
    with pytest.raises(DpapiError):
        protect("text-not-bytes", backend=FakeDpapiBackend())
    with pytest.raises(DpapiError) as entropy_error:
        protect(b"x", entropy=b"e" * 4_097, backend=FakeDpapiBackend())
    assert entropy_error.value.reason == "entropy_invalid"


def test_vault_roundtrip_with_atomic_write(tmp_path):
    vault = SecretVault(tmp_path / "secrets", backend=FakeDpapiBackend())
    vault.set_secret("api.key", b"value-1")
    assert vault.get_secret("api.key") == b"value-1"
    assert not list((tmp_path / "secrets").glob("*.tmp"))
    vault.set_secret("api.key", "قيمة-نصية")
    assert vault.get_secret("api.key") == "قيمة-نصية".encode("utf-8")
    assert vault.delete_secret("api.key") is True
    assert vault.delete_secret("api.key") is False
    with pytest.raises(DpapiError) as missing:
        vault.get_secret("api.key")
    assert missing.value.reason == "secret_missing"


def test_vault_rejects_unsafe_names(tmp_path):
    vault = SecretVault(tmp_path, backend=FakeDpapiBackend())
    for bad in ("", "UPPER", "../escape", "has space", "x" * 65):
        with pytest.raises(DpapiError) as error:
            vault.set_secret(bad, b"v")
        assert error.value.reason == "name_invalid"


def test_vault_lists_only_valid_names_in_sorted_order(tmp_path):
    vault = SecretVault(tmp_path, backend=FakeDpapiBackend())
    vault.set_secret("good.one", b"1")
    vault.set_secret("good-two", b"2")
    (tmp_path / "BAD name.secret").write_bytes(b"junk")
    # الترتيب ASCII: '-' (45) يسبق '.' (46)، والأحرف الكبيرة تُفلتر لأنها أسماء غير صالحة.
    assert vault.list_names() == ("good-two", "good.one")


def test_is_supported_matches_platform():
    import os

    assert is_supported() == (os.name == "nt")

