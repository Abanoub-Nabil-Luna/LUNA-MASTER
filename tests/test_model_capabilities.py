# -*- coding: utf-8 -*-
"""اختبارات سجل قدرات النماذج — بوابة التحقق الفعلي قبل الإعلان."""
from __future__ import annotations

import json
import urllib.error
import urllib.request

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


def test_deepseek_probe_reads_model_limits_and_modalities_from_models_api(store):
    def transport(url, headers):
        assert headers.get("Authorization") == "Bearer fake-key"
        return {"data": [
            {
                "id": "deepseek-flash",
                "name": "DeepSeek-V4.1-Flash-1214",
                "context_window": 1048576,
                "max_output_tokens": 393216,
                "input_modalities": ["text", "image"],
                "output_modalities": ["text"],
                "effort": {"supported_levels": ["low", "high", "max"], "default_level": "high"},
                "api_capabilities": {"anthropic_messages": {"tool_update": "addition-only"}},
            },
            {"id": "other-model"},
        ]}

    record = mc.probe_model(
        "deepseek", "deepseek-flash",
        api_key="fake-key", transport=transport, store=store,
    )
    assert record["verified"] is True
    assert record["checks"]["context_window_tokens"] == 1048576
    assert record["checks"]["max_output_tokens"] == 393216
    assert record["checks"]["input_modalities"] == ["image", "text"]
    assert record["checks"]["supported_effort_levels"] == ["low", "high", "max"]
    assert record["checks"]["api_capability_protocols"] == ["anthropic_messages"]

    verified = mc.verified_capabilities("deepseek", "deepseek-flash", store=store)
    assert verified["context_window_tokens"] == 1048576
    assert verified["max_output_tokens"] == 393216
    assert verified["image_input"] is True
    assert verified["default_effort_level"] == "high"


def test_deepseek_probe_never_matches_pro_to_flash_alias(store):
    record = mc.probe_model(
        "deepseek", "deepseek-v4-pro",
        api_key="fake-key",
        transport=lambda *_args: {"data": [{"id": "deepseek-flash"}]},
        store=store,
    )
    assert record["verified"] is False
    assert store.get("deepseek", "deepseek-v4-pro")["verified"] is False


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


def test_deepseek_account_probe_lists_models_and_balance_without_storing_key():
    calls = []

    def transport(url, headers):
        calls.append(url)
        assert headers["Authorization"] == "Bearer account-test-secret"
        if url.endswith("/models"):
            return {"data": [
                {
                    "id": "deepseek-flash",
                    "name": "DeepSeek-V4.1-Flash-1214",
                    "context_window": 1048576,
                    "max_output_tokens": 393216,
                    "input_modalities": ["text", "image"],
                    "output_modalities": ["text"],
                },
                {
                    "id": "deepseek-v4-pro",
                    "name": "DeepSeek-V4-Pro",
                    "context_window": 1048576,
                    "max_output_tokens": 393216,
                    "input_modalities": ["text"],
                    "output_modalities": ["text"],
                },
            ]}
        return {
            "is_available": True,
            "balance_infos": [{
                "currency": "USD", "total_balance": "12.5",
                "granted_balance": "2.5", "topped_up_balance": "10",
            }],
        }

    result = mc.probe_deepseek_account(api_key="account-test-secret", transport=transport)
    assert result["credential_valid"] is True
    assert result["models"]["ids"] == ["deepseek-flash", "deepseek-v4-pro"]
    assert result["models"]["catalog"][0]["context_window_tokens"] == 1048576
    assert result["models"]["catalog"][0]["max_output_tokens"] == 393216
    assert result["models"]["catalog"][0]["input_modalities"] == ["image", "text"]
    assert result["balance"]["is_available"] is True
    assert result["balance"]["balance_infos"][0]["total_balance"] == "12.5"
    assert calls == [
        "https://api.deepseek.com/models",
        "https://api.deepseek.com/user/balance",
    ]
    assert "account-test-secret" not in json.dumps(result)


def test_deepseek_account_probe_redacts_failed_credentials():
    def transport(url, headers):
        raise RuntimeError("HTTP 401 bearer=account-test-secret")

    result = mc.probe_deepseek_account(api_key="account-test-secret", transport=transport)
    assert result["credential_valid"] is False
    assert "account-test-secret" not in json.dumps(result)
    assert "account-test-secret" not in result["models"]["error"]
    assert "account-test-secret" not in result["balance"]["error"]


def test_deepseek_account_probe_requires_key_and_official_https_host(monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="DEEPSEEK_API_KEY"):
        mc.probe_deepseek_account(api_key="", transport=lambda *_args: {})
    with pytest.raises(ValueError, match="HTTPS"):
        mc.probe_deepseek_account(
            api_key="test",
            base_url="http://api.deepseek.com",
            transport=lambda *_args: {},
        )
    with pytest.raises(ValueError, match="api.deepseek.com"):
        mc.probe_deepseek_account(
            api_key="test",
            base_url="https://attacker.example",
            transport=lambda *_args: {},
        )
    with pytest.raises(ValueError, match="api.deepseek.com"):
        mc.probe_deepseek_account(
            api_key="test",
            base_url="https://api.deepseek.com:8443",
            transport=lambda *_args: {},
        )


def test_deepseek_context_and_output_limits_remain_advertised_not_verified(store):
    row = mc.verified_capabilities("deepseek", "deepseek-flash", store=store)
    assert row["verified"] is False
    assert row["context_window_tokens"] is None
    assert row["advertised_unverified"]["context_window_tokens"] == 1_048_576
    assert row["advertised_unverified"]["max_output_tokens"] == 393_216
    assert "list-models" in row["advertised_unverified"]["source"]


def test_deepseek_account_http_client_rejects_redirect_before_following_it(monkeypatch):
    requested = []
    redirect_location = "https://attacker.example/collect"

    class FakeOpener:
        def __init__(self, handlers):
            self.handler = next(
                item for item in handlers
                if isinstance(item, mc._RejectDeepSeekRedirects)
            )

        def open(self, request, timeout):
            requested.append(request.full_url)
            assert request.get_header("Authorization") == "Bearer test-secret"
            # Emulate urllib's redirect callback. A safe handler must stop here.
            return self.handler.redirect_request(
                request, None, 302, "Found", {}, redirect_location
            )

    def fake_build_opener(*handlers):
        return FakeOpener(handlers)

    monkeypatch.setattr(mc.urllib.request, "build_opener", fake_build_opener)
    with pytest.raises(urllib.error.HTTPError) as error:
        mc._http_get_json_no_redirect(
            "https://api.deepseek.com/models",
            {"Authorization": "Bearer test-secret"},
            timeout=1,
        )

    assert error.value.code == 302
    assert requested == ["https://api.deepseek.com/models"]
    assert redirect_location not in requested
    assert "test-secret" not in str(error.value)


def test_deepseek_account_opener_replaces_urllib_default_redirect_handler():
    opener = urllib.request.build_opener(mc._RejectDeepSeekRedirects())
    handlers = [
        handler for handler in opener.handlers
        if isinstance(handler, urllib.request.HTTPRedirectHandler)
    ]
    assert len(handlers) == 1
    assert type(handlers[0]) is mc._RejectDeepSeekRedirects


@pytest.mark.parametrize(
    "unpublished_model_id",
    ("deepseek-v4.1-flash", "deepseek-v4.1-flash-1214"),
)
def test_deepseek_internal_release_names_are_not_verified_as_api_model_ids(
    store, unpublished_model_id,
):
    record = mc.probe_model(
        "deepseek",
        unpublished_model_id,
        api_key="fake-key",
        transport=lambda *_args: {"data": [
            {"id": "deepseek-flash", "name": "DeepSeek-V4.1-Flash-1214"},
            {"id": "deepseek-v4-pro", "name": "DeepSeek-V4-Pro"},
        ]},
        store=store,
    )
    assert record["verified"] is False
    assert store.get("deepseek", unpublished_model_id)["verified"] is False
