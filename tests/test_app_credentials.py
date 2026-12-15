# -*- coding: utf-8 -*-
"""Tests for the DPAPI-backed app credential store (with injected test protector)."""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT / "modules" / "core" / "integrations"))

from app_credentials import AppCredentialError, AppCredentialStore  # noqa: E402


def _store(tmp_path, env=None):
    return AppCredentialStore(
        tmp_path / "credentials",
        env=env if env is not None else {},
        protector=lambda value: b"TEST-PROTECTED:" + value[::-1],
        unprotector=lambda value: value[len(b"TEST-PROTECTED:"):][::-1],
    )


def test_store_encrypts_and_restores_secrets_without_exposing_values(tmp_path):
    env = {}
    store = _store(tmp_path, env)
    store.set_secret("OPENAI_API_KEY", "unit-test-openai-key-value")
    store.set_secret("VEIO_LINEAR_CLIENT_SECRET", "linear-secret")

    assert env["OPENAI_API_KEY"] == "unit-test-openai-key-value"
    assert store.list_names() == ("OPENAI_API_KEY", "VEIO_LINEAR_CLIENT_SECRET")
    assert store.has_secret("OPENAI_API_KEY") is True
    assert b"unit-test-openai-key-value" not in store.path.read_bytes()
    assert b"linear-secret" not in store.path.read_bytes()

    restored = {}
    assert store.load_into(restored) == ("OPENAI_API_KEY", "VEIO_LINEAR_CLIENT_SECRET")
    assert restored == {
        "OPENAI_API_KEY": "unit-test-openai-key-value",
        "VEIO_LINEAR_CLIENT_SECRET": "linear-secret",
    }


def test_store_updates_and_removes_one_secret_without_dropping_the_others(tmp_path):
    env = {}
    store = _store(tmp_path, env)
    store.set_secret("OPENAI_API_KEY", "key-one")
    store.set_secret("GITHUB_TOKEN", "token-two")
    store.set_secret("OPENAI_API_KEY", "key-three")

    assert store.get_secret("OPENAI_API_KEY") == "key-three"
    assert store.delete_secret("OPENAI_API_KEY") is True
    assert store.get_secret("OPENAI_API_KEY") is None
    assert store.get_secret("GITHUB_TOKEN") == "token-two"
    assert "OPENAI_API_KEY" not in env


@pytest.mark.parametrize(
    "name",
    ["", "BAD-NAME", "1STARTS_WITH_NUMBER", "HAS SPACE", "A" * 129],
)
def test_store_rejects_invalid_environment_variable_names(tmp_path, name):
    store = _store(tmp_path)
    with pytest.raises(AppCredentialError):
        store.set_secret(name, "secret")


def test_store_refuses_empty_or_control_character_secrets(tmp_path):
    store = _store(tmp_path)
    with pytest.raises(AppCredentialError):
        store.set_secret("OPENAI_API_KEY", "")
    with pytest.raises(AppCredentialError):
        store.set_secret("OPENAI_API_KEY", "secret\nforged")


def test_store_rejects_plaintext_or_unknown_file_format(tmp_path):
    store = _store(tmp_path)
    store.root.mkdir(parents=True)
    store.path.write_text('{"OPENAI_API_KEY":"plaintext"}', encoding="utf-8")
    with pytest.raises(AppCredentialError, match="غير معروفة"):
        store.load_into({})


def test_store_rejects_tampered_or_invalid_protected_payload(tmp_path):
    store = _store(tmp_path)
    store.root.mkdir(parents=True)
    store.path.write_bytes(b"VEIO-APP-CREDENTIALS-1:corrupted")
    with pytest.raises(AppCredentialError):
        store.load_into({})


def test_store_refuses_symlinked_credential_file(tmp_path):
    store = _store(tmp_path)
    store.root.mkdir(parents=True)
    target = tmp_path / "not-credentials.txt"
    target.write_text("not a credential store", encoding="utf-8")
    try:
        store.path.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("Symlinks are not available in this test environment.")
    with pytest.raises(AppCredentialError, match="رابط رمزي"):
        store.load_into({})


def test_store_does_not_write_plaintext_on_non_windows_without_test_protector(tmp_path, monkeypatch):
    import app_credentials
    monkeypatch.setattr(app_credentials.os, "name", "posix")
    store = AppCredentialStore(tmp_path / "no-fallback", env={})
    with pytest.raises(AppCredentialError, match="DPAPI"):
        store.set_secret("OPENAI_API_KEY", "secret")
    assert not store.path.exists()



def test_store_rejects_symlinked_parent_directory(tmp_path):
    real_parent = tmp_path / "real-parent"
    real_parent.mkdir()
    linked_parent = tmp_path / "linked-parent"
    try:
        linked_parent.symlink_to(real_parent, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks are not available in this test environment.")

    store = _store(linked_parent / "credentials")
    with pytest.raises(AppCredentialError, match="رابط"):
        store.load_into({})


def test_store_serializes_updates_across_instances_and_threads(tmp_path):
    root = tmp_path / "shared-credentials"

    def write_one(index):
        store = AppCredentialStore(
            root,
            env={},
            protector=lambda value: b"TEST-PROTECTED:" + value[::-1],
            unprotector=lambda value: value[len(b"TEST-PROTECTED:"):][::-1],
        )
        store.set_secret(f"VEIO_TEST_KEY_{index}", f"secret-{index}")

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(write_one, range(24)))

    restored = AppCredentialStore(
        root,
        env={},
        protector=lambda value: b"TEST-PROTECTED:" + value[::-1],
        unprotector=lambda value: value[len(b"TEST-PROTECTED:"):][::-1],
    )
    values = {}
    restored.load_into(values)
    assert len(values) == 24
    for index in range(24):
        assert values[f"VEIO_TEST_KEY_{index}"] == f"secret-{index}"


def test_core_compatibility_import_finds_credentials_without_flat_integrations_path():
    import importlib
    import sys

    core_path = str(ROOT / "modules" / "core")
    integrations_path = str(ROOT / "modules" / "core" / "integrations")
    previous_path = list(sys.path)
    previous_module = sys.modules.pop("app_credentials", None)
    try:
        sys.path[:] = [core_path] + [
            item for item in sys.path if item not in {core_path, integrations_path}
        ]
        module = importlib.import_module("app_credentials")
        assert Path(module.__file__).resolve() == (
            ROOT / "modules" / "core" / "integrations" / "app_credentials.py"
        ).resolve()
        assert hasattr(module, "AppCredentialStore")
    finally:
        sys.path[:] = previous_path
        sys.modules.pop("app_credentials", None)
        if previous_module is not None:
            sys.modules["app_credentials"] = previous_module


def test_package_import_uses_namespaced_luna_oauth_for_dpapi(monkeypatch):
    import importlib
    import os
    import sys
    import types

    fake_oauth = types.ModuleType("integrations.luna_oauth")
    calls = []
    fake_oauth._dpapi_encrypt = lambda payload: calls.append(("encrypt", payload)) or b"protected"
    fake_oauth._dpapi_decrypt = lambda payload: calls.append(("decrypt", payload)) or b"plain"
    monkeypatch.setitem(sys.modules, "integrations.luna_oauth", fake_oauth)

    core_path = str(ROOT / "modules" / "core")
    previous_path = list(sys.path)
    previous_module = sys.modules.pop("integrations.app_credentials", None)
    try:
        sys.path[:] = [core_path] + [item for item in sys.path if item != core_path]
        module = importlib.import_module("integrations.app_credentials")
        store = module.AppCredentialStore(ROOT / "unused", env={})
        monkeypatch.setattr(os, "name", "nt")
        assert store._protect(b"secret") == b"protected"
        assert store._unprotect(b"ciphertext") == b"plain"
        assert calls == [("encrypt", b"secret"), ("decrypt", b"ciphertext")]
    finally:
        sys.path[:] = previous_path
        sys.modules.pop("integrations.app_credentials", None)
        if previous_module is not None:
            sys.modules["integrations.app_credentials"] = previous_module
