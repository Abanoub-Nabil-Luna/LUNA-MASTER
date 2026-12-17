# -*- coding: utf-8 -*-
"""اختبارات مخزن الأسرار (Credential Manager/DPAPI) — نظام #6.

تغطي: التحقق الصارم للأسماء والقيم، دورة حياة كاملة عبر خلفيات محقونة،
حدود حجم Credential Manager، صيغة ملف DPAPI وسلامة المسار، والسلوك
المقصود fail-closed خارج Windows. لا تلمس هذه الاختبارات خزنة النظام الحقيقية.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _candidate in (
    str(ROOT),
    str(ROOT / "modules"),
    str(ROOT / "modules" / "core"),
    str(ROOT / "modules" / "core" / "integrations"),
):
    if _candidate not in sys.path:
        sys.path.insert(0, _candidate)

from modules.core.integrations.loky_secret_vault import (  # noqa: E402
    BACKEND_CREDMAN,
    BACKEND_DPAPI_FILE,
    CRED_MAX_BLOB_BYTES,
    CredentialManagerBackend,
    DpapiFileBackend,
    SecretVault,
    SecretVaultError,
    SecretVaultUnavailable,
    VAULT_MAGIC,
    default_vault_root,
    describe_platform_support,
    validate_secret_name,
    validate_secret_value,
)


class FakePrimitives:
    """بدائل اختبار لعمليات advapi32 على مستوى target/bytes — بلا نظام ملفات."""

    def __init__(self):
        self.store: dict = {}
        self.fail_on_write: bool = False

    def write(self, target: str, blob: bytes) -> None:
        if self.fail_on_write:
            raise OSError(5, "access denied")
        self.store[target] = bytes(blob)

    def read(self, target: str):
        return self.store.get(target)

    def delete(self, target: str) -> bool:
        return self.store.pop(target, None) is not None

    def enumerate(self, prefix_filter: str) -> list:
        prefix = prefix_filter[:-1] if prefix_filter.endswith("*") else prefix_filter
        return [target for target in self.store if target.startswith(prefix)]


def _vault() -> tuple:
    primitives = FakePrimitives()
    backend = CredentialManagerBackend(primitives=primitives)
    vault = SecretVault(backend=backend)
    return vault, primitives


# ----------------------------- تحقق الأسماء والقيم -----------------------------

def test_validate_secret_name_accepts_sane_names():
    assert validate_secret_name("GITHUB_TOKEN_1") == "GITHUB_TOKEN_1"
    assert validate_secret_name("api.key-2") == "api.key-2"


@pytest.mark.parametrize("bad", ["", "  ", "../evil", "has space", "unicode-سر", "-startsdash", "x" * 129])
def test_validate_secret_name_rejects_bad_names(bad):
    with pytest.raises(SecretVaultError):
        validate_secret_name(bad)


def test_validate_secret_value_encodes_utf8():
    data = validate_secret_value("s3cret-قيمة")
    assert data.decode("utf-8") == "s3cret-قيمة"


def test_validate_secret_value_rejects_empty_and_control_chars():
    with pytest.raises(SecretVaultError):
        validate_secret_value("   ")
    with pytest.raises(SecretVaultError):
        validate_secret_value("bad\x00value")
    with pytest.raises(SecretVaultError):
        validate_secret_value("x" * 20000)


# --------------------------- دورة الحياة عبر خلفية محقونة ---------------------------

def test_vault_roundtrip_with_injected_backend():
    vault, _ = _vault()
    assert vault.backend_mode == "injected"
    vault.set_secret("token_a", "alpha")
    vault.set_secret("token_b", "beta")
    assert vault.get_secret("token_a") == "alpha"
    assert vault.has_secret("token_b") is True
    assert vault.list_secret_names() == ("token_a", "token_b")
    assert vault.delete_secret("token_a") is True
    assert vault.delete_secret("token_a") is False
    assert vault.has_secret("token_a") is False


def test_vault_get_missing_returns_none():
    vault, _ = _vault()
    assert vault.get_secret("missing") is None
    assert vault.has_secret("missing") is False


def test_vault_rejects_invalid_name_and_value_before_touching_backend():
    vault, primitives = _vault()
    with pytest.raises(SecretVaultError):
        vault.set_secret("../evil", "value")
    with pytest.raises(SecretVaultError):
        vault.set_secret("ok_name", "   ")
    assert primitives.store == {}


def test_backend_wraps_primitive_errors_in_arabic():
    primitives = FakePrimitives()
    primitives.fail_on_write = True
    backend = CredentialManagerBackend(primitives=primitives)
    with pytest.raises(SecretVaultError) as excinfo:
        backend.write("token", b"data")
    assert "تعذر حفظ السر" in str(excinfo.value)


def test_credman_rejects_oversized_blob_with_guidance():
    backend = CredentialManagerBackend(primitives=FakePrimitives())
    with pytest.raises(SecretVaultError) as excinfo:
        backend.write("token", b"x" * (CRED_MAX_BLOB_BYTES + 1))
    assert "dpapi_file" in str(excinfo.value)


def test_credman_list_names_strips_prefix_and_dedupes():
    primitives = FakePrimitives()
    backend = CredentialManagerBackend(primitives=primitives)
    backend.write("alpha", b"1")
    backend.write("beta", b"2")
    primitives.store["OTHER_APP_unrelated"] = b"zz"
    assert backend.list_names() == ("alpha", "beta")


# ------------------------------ خلفية ملفات DPAPI ------------------------------

def _rot_protector(payload: bytes) -> bytes:
    return b"ENC:" + bytes(reversed(payload))


def _rot_unprotector(payload: bytes) -> bytes:
    if not payload.startswith(b"ENC:"):
        raise ValueError("bad format")
    return bytes(reversed(payload[4:]))


def test_dpapi_file_backend_roundtrip_with_injected_crypto(tmp_path):
    backend = DpapiFileBackend(
        root=tmp_path, protector=_rot_protector, unprotector=_rot_unprotector
    )
    backend.write("token_x", b"secret-bytes")
    stored = (tmp_path / "token_x.bin").read_bytes()
    assert stored.startswith(VAULT_MAGIC)
    assert b"secret-bytes" not in stored
    assert backend.read("token_x") == b"secret-bytes"
    assert backend.list_names() == ("token_x",)
    assert backend.delete("token_x") is True
    assert backend.delete("token_x") is False
    assert backend.read("token_x") is None


def test_dpapi_file_backend_rejects_unknown_magic(tmp_path):
    backend = DpapiFileBackend(
        root=tmp_path, protector=_rot_protector, unprotector=_rot_unprotector
    )
    (tmp_path / "rogue.bin").write_bytes(b"NOT-OUR-FORMAT")
    with pytest.raises(SecretVaultError) as excinfo:
        backend.read("rogue")
    assert "صيغة ملف السر غير معروفة" in str(excinfo.value)


def test_dpapi_file_backend_rejects_oversized_file(tmp_path):
    backend = DpapiFileBackend(
        root=tmp_path, protector=_rot_protector, unprotector=_rot_unprotector
    )
    big = tmp_path / "big.bin"
    big.write_bytes(VAULT_MAGIC + b"z" * (1024 * 1024 + 1))
    with pytest.raises(SecretVaultError):
        backend.read("big")


def test_dpapi_file_backend_default_crypto_fails_closed_off_windows(tmp_path, monkeypatch):
    monkeypatch.setattr(os, "name", "linux")
    backend = DpapiFileBackend(root=tmp_path)
    with pytest.raises(SecretVaultUnavailable):
        backend.write("token", b"value")


def test_dpapi_file_backend_wraps_unprotect_errors(tmp_path):
    backend = DpapiFileBackend(root=tmp_path, protector=_rot_protector, unprotector=None)
    monkeypatch_free = DpapiFileBackend(
        root=tmp_path, protector=_rot_protector, unprotector=lambda payload: (_ for _ in ()).throw(ValueError("boom"))
    )
    monkeypatch_free.write("token", b"value")
    with pytest.raises(SecretVaultError) as excinfo:
        monkeypatch_free.read("token")
    assert "تعذر فك تشفير السر" in str(excinfo.value)
    backend.read  # التأكد من وجود الواجهة دون استدعاء حقيقي


# --------------------------- الواجهة الموحدة وfail-closed ---------------------------

def test_default_vault_on_windows_selects_credential_manager(monkeypatch):
    monkeypatch.setattr(os, "name", "nt")
    vault = SecretVault()
    assert vault.backend_mode == BACKEND_CREDMAN


def test_default_vault_prefers_dpapi_file_when_requested(monkeypatch, tmp_path):
    monkeypatch.setattr(os, "name", "nt")
    vault = SecretVault(prefer=BACKEND_DPAPI_FILE, env={"LOCALAPPDATA": str(tmp_path)})
    assert vault.backend_mode == BACKEND_DPAPI_FILE


def test_default_vault_outside_windows_is_unavailable_and_fail_closed(monkeypatch):
    monkeypatch.setattr(os, "name", "linux")
    vault = SecretVault()
    assert vault.backend_mode == "unavailable"
    with pytest.raises(SecretVaultUnavailable) as excinfo:
        vault.set_secret("token", "value")
    assert "fail-closed" in str(excinfo.value)
    with pytest.raises(SecretVaultUnavailable):
        vault.get_secret("token")
    with pytest.raises(SecretVaultUnavailable):
        vault.delete_secret("token")
    with pytest.raises(SecretVaultUnavailable):
        vault.list_secret_names()


def test_describe_platform_support_reports_fail_closed_policy(monkeypatch):
    monkeypatch.setattr(os, "name", "linux")
    report = describe_platform_support()
    assert report["windows"] is False
    assert report["default_backend"] is None
    assert report["fail_closed_off_windows"] is True
    monkeypatch.setattr(os, "name", "nt")
    report = describe_platform_support()
    assert report["windows"] is True
    assert report["default_backend"] == BACKEND_CREDMAN


def test_default_vault_root_layout(monkeypatch, tmp_path):
    monkeypatch.setattr(os, "name", "nt")
    root = default_vault_root(env={"LOCALAPPDATA": str(tmp_path)})
    assert root == Path(tmp_path) / "VEIO" / "secret_vault"
    monkeypatch.setattr(os, "name", "linux")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    root = default_vault_root()
    assert root == Path(tmp_path / "xdg") / "veio" / "secret_vault"
