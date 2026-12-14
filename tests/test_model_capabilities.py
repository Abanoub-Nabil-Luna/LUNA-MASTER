# -*- coding: utf-8 -*-
"""اختبارات سجل قدرات النماذج — بوابة التحقق الفعلي قبل الإعلان."""
from __future__ import annotations

import json

import pytest

from modules.core.providers import model_capabilities as mc
from modules.core.providers.provider_registry import PROVIDER_REGISTRY


@pytest.fixture()
def store(tmp_path):
    return mc.ModelVerificationStore(tmp_path / "verif" / "model_capability_verification.json")


def test_every_provider_default_model_has_a_catalog_row(store):
    rows = mc.model_catalog(store=store)
    covered = {(row["provider_id"], row["model_id"]) for row in rows}
    for provider_id, definition in PROVIDER_REGISTRY.items():
        assert (provider_id, definition.default_model) in covered


def test_unverified_model_advertises_nothing_as_fact(store):
    row = mc.verified_capabilities("gemini", "gemini-3.8-flash", store=store)
    assert row["verified"] is False
    assert row["context_window_tokens"] is None
    assert row["image_input"] is False


def test_gemini_probe_records_verified_context_limit(store):
    def transport(url, headers):
        assert "inputTokenLimit" not in url
        assert headers.get("x-goog-api-key") == "fake-key"
        return {"inputTokenLimit": 1048576, "supportedGenerationMethods": ["generateContent"]}

    record = mc.probe_model(
        "gemini", "gemini-3.8-flash",
        api_key="fake-key", transport=transport, store=store,
    )
    assert record["verified"] is True
    assert record["checks"]["context_window_tokens"] == 1048576
    row = mc.verified_capabilities("gemini", "gemini-3.8-flash", store=store)
    assert row["verified"] is True
    assert row["context_window_tokens"] == 1048576


def test_openai_compatible_probe_checks_model_existence_only(store):
    def transport(url, headers):
        assert headers.get("Authorization") == "Bearer fake-key"
        return {"data": [{"id": "deepseek-flash"}, {"id": "other-model"}]}

    record = mc.probe_model(
        "deepseek", "deepseek-flash",
        api_key="fake-key", transport=transport, store=store,
    )
    assert record["verified"] is True
    assert "context_window_tokens" not in record["checks"]


def test_missing_model_is_recorded_as_unverified(store):
    def transport(url, headers):
        return {"data": [{"id": "other-model"}]}

    record = mc.probe_model(
        "deepseek", "not-a-real-model",
        api_key="fake-key", transport=transport, store=store,
    )
    assert record["verified"] is False
    row = mc.verified_capabilities("deepseek", "not-a-real-model", store=store)
    assert row["verified"] is False
    assert row["context_window_tokens"] is None


def test_probe_failure_is_recorded_without_secrets(store):
    def transport(url, headers):
        raise RuntimeError("HTTP 401 key=fake-key")

    record = mc.probe_model(
        "gemini", "gemini-3.8-flash",
        api_key="fake-key", transport=transport, store=store,
    )
    assert record["verified"] is False
    assert "fake-key" not in json.dumps(record)


def test_probe_requires_key_and_never_fakes_success(store):
    with pytest.raises(RuntimeError):
        mc.probe_model("gemini", "gemini-3.8-flash", transport=lambda url, headers: {}, store=store)
    assert store.get("gemini", "gemini-3.8-flash") is None


def test_store_survives_corrupt_file(tmp_path):
    path = tmp_path / "verif.json"
    path.write_text("not-json{", encoding="utf-8")
    store = mc.ModelVerificationStore(path)
    assert store.get("gemini", "x") is None
    store.record("gemini", "x", verified=True, method="probe:test", evidence="ok", checks={})
    assert store.get("gemini", "x")["verified"] is True
