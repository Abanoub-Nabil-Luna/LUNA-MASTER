import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "modules" / "core"))
from lok_model_router import ModelRouter, ModelRouterError
from modules.core.features.loky_group1 import GroupOneServices


def test_default_is_gemini_registry_model_with_local_first_fallback(monkeypatch):
    """قرار المالك D-06/1: Gemini أساسي + محلي (ollama) أول احتياط ثم groq."""
    monkeypatch.delenv("LOKY_PROVIDER", raising=False)
    monkeypatch.delenv("LOKY_GEMINI_MODEL", raising=False)
    router = ModelRouter.from_env()
    assert router.provider == "gemini"
    assert router.model == ModelRouter.DEFAULTS["gemini"][0]
    assert router.model == "gemini-3.8-flash"
    assert router.endpoint == "https://generativelanguage.googleapis.com/v1beta"
    assert router.fallbacks == ["ollama", "groq"]


@pytest.mark.parametrize("legacy_model", ["gemini-2.0-flash", "gemini-2.5-flash"])
def test_legacy_gemini_model_in_old_env_is_migrated(monkeypatch, legacy_model):
    monkeypatch.delenv("LOKY_PROVIDER", raising=False)
    monkeypatch.setenv("LOKY_GEMINI_MODEL", legacy_model)
    router = ModelRouter.from_env()
    assert router.model == "gemini-3.8-flash"
    assert os.environ["LOKY_GEMINI_MODEL"] == "gemini-3.8-flash"


def test_explicit_groq_keeps_gemini_fallback(monkeypatch):
    monkeypatch.setenv("LOKY_PROVIDER", "groq")
    router = ModelRouter.from_env()
    assert router.provider == "groq"
    assert router.fallbacks == ["gemini"]


def test_provider_aliases_and_local_ollama_needs_no_api_key(monkeypatch):
    for key in ("GROQ_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    router = ModelRouter("google")
    assert router.provider == "gemini"
    local = ModelRouter("ollama", model="llama3.2")
    assert local.is_ready()
    assert local.model == "llama3.2"


def test_missing_cloud_key_fails_before_network(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    router = ModelRouter("openai", model="gpt-test")
    with patch.object(router, "_request") as request:
        try:
            router.complete([{"role": "user", "content": "hi"}])
            assert False, "expected missing-key error"
        except ModelRouterError as exc:
            assert "OPENAI_API_KEY" in str(exc)
        request.assert_not_called()


def test_openai_compatible_provider_request(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-secret")
    router = ModelRouter("groq")
    captured = {}
    def fake_post(url, payload, headers):
        captured.update(url=url, payload=payload, headers=headers)
        return {"choices": [{"message": {"content": "تمام"}}]}
    monkeypatch.setattr(router, "_post_json", fake_post)
    answer = router.complete([{"role": "user", "content": "مرحبا"}], max_tokens=77)
    assert answer == "تمام"
    assert captured["url"].endswith("/chat/completions")
    assert captured["payload"]["model"] == "openai/gpt-oss-20b"
    assert captured["payload"]["max_completion_tokens"] == 77
    assert captured["payload"]["include_reasoning"] is False
    assert captured["headers"]["Authorization"] == "Bearer test-secret"


def test_task_routing_is_opt_in_and_respects_selected_default(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "g")
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setenv("LOKY_TASK_PROVIDER_MAP", '{"research":"gemini"}')
    router = ModelRouter("groq")
    assert router.is_ready("research")
    assert router.is_ready("chat")
    calls = []
    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        calls.append((provider, model))
        return "ok"
    monkeypatch.setattr(router, "_request", fake_request)
    assert router.complete([{"role": "user", "content": "hi"}], purpose="research") == "ok"
    assert calls[0][0] == "gemini"
    calls.clear()
    router.complete([{"role": "user", "content": "hi"}], purpose="chat")
    assert calls[0] == ("groq", "openai/gpt-oss-20b")


def test_invalid_optional_fallback_is_ignored_and_endpoint_is_validated(monkeypatch):
    monkeypatch.setenv("LOKY_PROVIDER_FALLBACKS", "made-up-provider,ollama")
    router = ModelRouter.from_env()
    assert router.fallbacks == ["ollama"]
    try:
        ModelRouter("openai", endpoint="file:///secret")
        assert False, "invalid endpoint should be rejected"
    except ValueError:
        pass


def test_groq_429_uses_gemini_backup_when_key_is_available(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "groq-secret")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    monkeypatch.delenv("LOKY_PROVIDER_FALLBACKS", raising=False)
    monkeypatch.setenv("LOKY_PROVIDER", "groq")
    router = ModelRouter.from_env()
    assert router.fallbacks == ["gemini"]
    calls = []

    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        calls.append(provider)
        if provider == "groq":
            raise ModelRouterError('HTTP 429: rate_limit_exceeded')
        assert provider == "gemini"
        assert key == "gemini-secret"
        return "تم الرد من Gemini"

    monkeypatch.setattr(router, "_request", fake_request)
    result = router.complete_with_info([{"role": "user", "content": "اختبار"}])
    assert result["text"] == "تم الرد من Gemini"
    assert result["provider"] == "gemini"
    assert result["fallback_used"] is True
    assert calls == ["groq", "gemini"]
    assert "secret" not in repr(result)


def test_gemini_primary_without_key_falls_to_local_then_groq(monkeypatch):
    """قرار D-06/1: بلا مفتاح Gemini → المحلي (ollama) أولًا ثم groq."""
    monkeypatch.setenv("GROQ_API_KEY", "groq-secret")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("LOKY_PROVIDER_FALLBACKS", raising=False)
    router = ModelRouter.from_env()
    calls = []

    def fake_request(provider, *args, **kwargs):
        calls.append(provider)
        raise ModelRouterError("HTTP 429: rate_limit_exceeded")

    monkeypatch.setattr(router, "_request", fake_request)
    try:
        router.complete([{"role": "user", "content": "اختبار"}])
        assert False, "expected provider error"
    except ModelRouterError as exc:
        assert "GEMINI_API_KEY" in str(exc)
    assert calls == ["ollama", "groq"]


def test_fallback_can_be_disabled_explicitly(monkeypatch):
    monkeypatch.setenv("LOKY_PROVIDER", "groq")
    monkeypatch.setenv("LOKY_PROVIDER_FALLBACKS", "none")
    router = ModelRouter.from_env()
    assert router.fallbacks == []


def test_gpt_oss_groq_uses_completion_budget_and_hides_reasoning(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "groq-test-key")
    monkeypatch.setenv("LOKY_GROQ_REASONING_EFFORT", "low")
    router = ModelRouter("groq", model="openai/gpt-oss-20b")
    captured = {}

    def fake_post(url, payload, headers):
        captured.update(url=url, payload=payload, headers=headers)
        return {"choices": [{"message": {"content": "إجابة واضحة"}, "finish_reason": "stop"}]}

    monkeypatch.setattr(router, "_post_json", fake_post)
    result = router.complete([{"role": "user", "content": "اختبار"}], max_tokens=1536)
    assert result == "إجابة واضحة"
    assert captured["payload"]["max_completion_tokens"] == 1536
    assert "max_tokens" not in captured["payload"]
    assert captured["payload"]["include_reasoning"] is False
    assert captured["payload"]["reasoning_effort"] == "low"


def test_gpt_oss_groq_empty_response_has_actionable_error(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "groq-test-key")
    router = ModelRouter("groq", model="openai/gpt-oss-20b")
    monkeypatch.setattr(router, "_post_json", lambda *a, **k: {
        "choices": [{"message": {"content": None}, "finish_reason": "length"}]
    })
    try:
        router.complete([{"role": "user", "content": "اختبار"}])
        assert False, "expected an actionable empty-output error"
    except ModelRouterError as exc:
        assert "انتهت ميزانية التوليد" in str(exc)


def test_groq_empty_response_falls_back_to_configured_ollama(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "groq-test-key")
    monkeypatch.setenv("LOKY_PROVIDER", "groq")
    monkeypatch.setenv("LOKY_PROVIDER_FALLBACKS", "ollama")
    router = ModelRouter.from_env()
    calls = []

    def fake_post(url, payload, headers):
        calls.append(url)
        if url.endswith("/chat/completions"):
            return {"choices": [{"message": {"content": ""}, "finish_reason": "stop"}]}
        return {"message": {"content": "رد محلي احتياطي"}}

    monkeypatch.setattr(router, "_post_json", fake_post)
    result = router.complete_with_info([{"role": "user", "content": "اختبار"}])
    assert result["text"] == "رد محلي احتياطي"
    assert result["provider"] == "ollama"
    assert result["fallback_used"] is True
    assert len(calls) == 2


def test_groq_content_part_array_is_joined(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "groq-test-key")
    router = ModelRouter("groq", model="llama-compatible")
    monkeypatch.setattr(router, "_post_json", lambda *a, **k: {
        "choices": [{"message": {"content": [
            {"type": "text", "text": "جزء أول"},
            {"type": "text", "text": " وجزء ثانٍ"},
        ]}, "finish_reason": "stop"}]
    })
    assert router.complete([{"role": "user", "content": "اختبار"}]) == "جزء أول وجزء ثانٍ"


def test_privacy_mode_readiness_requires_local_ollama(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "cloud-secret")
    router = ModelRouter("gemini", fallbacks=[])
    assert router.is_ready("chat") is True
    assert router.is_ready("chat", allow_cloud=False) is False

    local_fallback = ModelRouter("gemini", fallbacks=["ollama"])
    assert local_fallback.is_ready("chat", allow_cloud=False) is True


def test_privacy_mode_discards_cloud_task_routes_and_uses_only_ollama(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    monkeypatch.setenv("OPENAI_API_KEY", "openai-secret")
    monkeypatch.setenv("LOKY_TASK_PROVIDER_MAP", '{"chat":"openai"}')
    router = ModelRouter("gemini", fallbacks=["ollama"])
    calls = []

    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        calls.append((provider, endpoint, key))
        if provider != "ollama":
            raise AssertionError("privacy mode attempted a cloud provider")
        return "رد محلي"

    monkeypatch.setattr(router, "_request", fake_request)
    result = router.complete_with_info(
        [{"role": "user", "content": "اختبار خاص"}],
        allow_cloud=False,
    )
    assert result["text"] == "رد محلي"
    assert result["provider"] == "ollama"
    assert calls and all(provider == "ollama" for provider, _, _ in calls)
    assert "gemini-secret" not in repr(result)
    assert "openai-secret" not in repr(result)


def test_privacy_mode_fails_closed_when_local_provider_is_missing(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    monkeypatch.setenv("LOKY_TASK_PROVIDER_MAP", '{"chat":"gemini"}')
    router = ModelRouter("gemini", fallbacks=[])
    calls = []
    monkeypatch.setattr(router, "_request", lambda *args, **kwargs: calls.append(args[0]) or "cloud")
    try:
        router.complete(
            [{"role": "user", "content": "لا ترسلني للسحابة"}],
            allow_cloud=False,
        )
        assert False, "privacy mode must fail closed without Ollama"
    except ModelRouterError as exc:
        assert "وضع الخصوصية" in str(exc)
    assert calls == []


def test_privacy_mode_does_not_send_images_to_gemini(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    router = ModelRouter("gemini", fallbacks=["ollama"])
    calls = []
    monkeypatch.setattr(router, "_request", lambda *args, **kwargs: calls.append(args[0]) or "cloud")
    try:
        router.complete(
            [{"role": "user", "content": "حلل الصورة", "images": [{"mime": "image/jpeg", "data": "BASE64"}]}],
            allow_cloud=False,
        )
        assert False, "images must not be sent to Gemini in privacy mode"
    except ModelRouterError as exc:
        assert "يمنع إرسال الصور" in str(exc)
    assert calls == []


def test_ollama_local_provider_rejects_non_loopback_endpoint(monkeypatch):
    monkeypatch.setenv("LOKY_OLLAMA_BASE_URL", "https://ollama.example.com:11434")
    router = ModelRouter("gemini", fallbacks=["ollama"])
    assert router.is_ready("chat", allow_cloud=False) is False
    calls = []
    monkeypatch.setattr(router, "_request", lambda *a, **k: calls.append(a[0]) or "must not run")
    try:
        router.complete(
            [{"role": "user", "content": "private local request"}],
            allow_cloud=False,
        )
        assert False, "remote Ollama endpoint must not qualify as local"
    except ModelRouterError as exc:
        assert "وضع الخصوصية" in str(exc) or "localhost" in str(exc)
    assert calls == []


def test_primary_ollama_rejects_remote_endpoint_at_configuration(monkeypatch):
    try:
        ModelRouter("ollama", endpoint="https://remote.example.com:11434")
        assert False, "remote Ollama endpoint must be rejected"
    except ValueError as exc:
        assert "localhost" in str(exc) or "loopback" in str(exc)


def test_ollama_accepts_only_loopback_http_endpoints():
    for endpoint in (
        "http://127.0.0.1:11434",
        "http://localhost:11434",
        "http://[::1]:11434",
    ):
        assert ModelRouter._is_local_ollama_endpoint(endpoint) is True
    for endpoint in (
        "https://127.0.0.1:11434",
        "http://192.168.1.10:11434",
        "http://ollama.local:11434",
        "http://localhost:11434/v1",
        "http://user:pass@localhost:11434",
    ):
        assert ModelRouter._is_local_ollama_endpoint(endpoint) is False


def test_authentication_failure_skips_remaining_models_for_same_provider(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "bad-gemini-key")
    monkeypatch.setenv("GROQ_API_KEY", "groq-key")
    monkeypatch.setenv("LOKY_GEMINI_FALLBACK_MODELS", "gemini-alt-1,gemini-alt-2")
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "0")
    router = ModelRouter("gemini", fallbacks=["groq"])
    calls = []

    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        calls.append((provider, model))
        if provider == "gemini":
            raise ModelRouterError("HTTP 401: invalid api key")
        return "Groq fallback response"

    monkeypatch.setattr(router, "_request", fake_request)
    result = router.complete_with_info(
        [{"role": "user", "content": "test"}],
        purpose="research",
    )
    assert result["text"] == "Groq fallback response"
    assert result["provider"] == "groq"
    assert calls == [("gemini", router.model), ("groq", router.DEFAULTS["groq"][0])]


def test_chat_race_skips_unstarted_models_of_provider_after_auth_failure(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "bad-gemini-key")
    monkeypatch.setenv("GROQ_API_KEY", "groq-key")
    monkeypatch.setenv("LOKY_GEMINI_FALLBACK_MODELS", "gemini-alt-1")
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "5")
    monkeypatch.setenv("LOKY_HEDGE_DELAY", "1")
    router = ModelRouter("gemini", fallbacks=["groq"])
    calls = []

    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        calls.append((provider, model))
        if provider == "gemini":
            raise ModelRouterError("HTTP 403: access denied")
        return "Groq won the race"

    monkeypatch.setattr(router, "_request", fake_request)
    result = router.complete_with_info(
        [{"role": "user", "content": "test"}],
        purpose="chat",
    )
    assert result["text"] == "Groq won the race"
    assert result["provider"] == "groq"
    assert calls.count(("gemini", router.model)) == 1
    assert ("gemini", "gemini-alt-1") not in calls

def test_nvidia_nemotron_alias_defaults_and_missing_key(monkeypatch):
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    monkeypatch.delenv("LOKY_NVIDIA_MODEL", raising=False)
    monkeypatch.delenv("LOKY_NVIDIA_BASE_URL", raising=False)
    router = ModelRouter("nemotron")
    assert router.provider == "nvidia"
    assert router.model == "nvidia/nemotron-3-ultra-550b-a55b"
    assert router.endpoint == "https://integrate.api.nvidia.com/v1"
    assert router.api_key_env == "NVIDIA_API_KEY"
    assert router.is_ready() is False
    assert router.is_ready(allow_cloud=False) is False


def test_nvidia_nim_uses_openai_compatible_chat_completions(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-test-secret")
    monkeypatch.setenv("LOKY_NVIDIA_TOP_P", "0.95")
    monkeypatch.setenv("LOKY_NVIDIA_MAX_OUTPUT_TOKENS", "32768")
    monkeypatch.setenv("LOKY_NVIDIA_ENABLE_THINKING", "on")
    router = ModelRouter("nvidia")
    captured = {}

    def fake_post(url, payload, headers):
        captured.update(url=url, payload=payload, headers=headers)
        return {"choices": [{"message": {"content": "Nemotron response"}, "finish_reason": "stop"}]}

    monkeypatch.setattr(router, "_post_json", fake_post)
    result = router.complete_with_info(
        [{"role": "user", "content": "اختبار"}],
        max_tokens=50000,
    )
    assert result["text"] == "Nemotron response"
    assert result["provider"] == "nvidia"
    assert captured["url"] == "https://integrate.api.nvidia.com/v1/chat/completions"
    assert captured["payload"]["model"] == "nvidia/nemotron-3-ultra-550b-a55b"
    assert captured["payload"]["max_tokens"] == 32768
    assert captured["payload"]["top_p"] == 0.95
    assert captured["headers"]["Authorization"] == "Bearer nvapi-test-secret"
    assert "chat_template_kwargs" not in captured["payload"]


def test_nvidia_can_disable_reasoning_without_changing_default(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-test-secret")
    monkeypatch.setenv("LOKY_NVIDIA_ENABLE_THINKING", "off")
    router = ModelRouter("nvidia")
    captured = {}

    def fake_post(url, payload, headers):
        captured.update(payload=payload)
        return {"choices": [{"message": {"content": "Response"}, "finish_reason": "stop"}]}

    monkeypatch.setattr(router, "_post_json", fake_post)
    assert router.complete([{"role": "user", "content": "test"}]) == "Response"
    assert captured["payload"]["chat_template_kwargs"] == {"enable_thinking": False}


def test_nvidia_auth_failure_uses_only_explicit_fallback(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-invalid")
    monkeypatch.setenv("GROQ_API_KEY", "groq-test")
    monkeypatch.setenv("LOKY_PROVIDER", "nvidia")
    monkeypatch.setenv("LOKY_PROVIDER_FALLBACKS", "groq")
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "0")
    router = ModelRouter.from_env()
    calls = []

    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        calls.append(provider)
        if provider == "nvidia":
            raise ModelRouterError("HTTP 401: invalid NVIDIA API key")
        return "Groq fallback"

    monkeypatch.setattr(router, "_request", fake_request)
    result = router.complete_with_info([{"role": "user", "content": "test"}], purpose="research")
    assert result["text"] == "Groq fallback"
    assert result["provider"] == "groq"
    assert calls == ["nvidia", "groq"]


def test_nvidia_api_key_is_redacted_from_provider_errors(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-sensitive-value")
    router = ModelRouter("nvidia")
    safe = router._safe_error(RuntimeError("authentication failed nvapi-sensitive-value"))
    assert "nvapi-sensitive-value" not in safe
    assert "[REDACTED]" in safe


# --- المرحلة 3: أخطاء 403/500/timeout — تصنيف واضح وبديل مُهيأ فقط -------------------

def test_403_is_auth_error_skips_provider_models_and_uses_configured_fallback(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-key")
    monkeypatch.setenv("GROQ_API_KEY", "groq-key")
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "0")
    router = ModelRouter("gemini", fallbacks=["groq"])
    calls = []

    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        calls.append((provider, model))
        if provider == "gemini":
            raise ModelRouterError("HTTP 403: permission denied for this key")
        return "groq ok"

    monkeypatch.setattr(router, "_request", fake_request)
    result = router.complete_with_info([{"role": "user", "content": "hi"}], purpose="research")
    assert result["provider"] == "groq"
    gemini_calls = [c for c in calls if c[0] == "gemini"]
    assert gemini_calls == [( "gemini", router.model)], "403 must not retry other model ids of the same provider"


def test_500_tries_next_configured_candidate_then_reports_cleanly(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-key")
    monkeypatch.setenv("GROQ_API_KEY", "groq-key")
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "0")
    router = ModelRouter("gemini", fallbacks=["groq"])
    calls = []

    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        calls.append(provider)
        if provider == "gemini":
            raise ModelRouterError("HTTP 500: internal server error")
        return "groq ok"

    monkeypatch.setattr(router, "_request", fake_request)
    result = router.complete_with_info([{"role": "user", "content": "hi"}], purpose="research")
    assert result["provider"] == "groq"
    assert calls[0] == "gemini"

    def always_500(provider, model, endpoint, key, messages, temperature, max_tokens):
        raise ModelRouterError("HTTP 500: internal server error")

    monkeypatch.setattr(router, "_request", always_500)
    with pytest.raises(ModelRouterError) as exc_info:
        router.complete_with_info([{"role": "user", "content": "hi"}], purpose="research")
    assert "gemini" in str(exc_info.value) and "groq" in str(exc_info.value)
    assert "gemini-key" not in str(exc_info.value) and "groq-key" not in str(exc_info.value)


def test_timeout_is_reported_and_never_leaks_the_key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "super-secret-gemini-key")
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "0")
    router = ModelRouter("gemini")

    def slow_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        raise TimeoutError(f"request to {endpoint} timed out after 45s with key {key}")

    monkeypatch.setattr(router, "_request", slow_request)
    with pytest.raises(ModelRouterError) as exc_info:
        router.complete_with_info([{"role": "user", "content": "hi"}], purpose="research")
    message = str(exc_info.value)
    assert "super-secret-gemini-key" not in message
    assert "gemini" in message


def test_status_and_complete_info_show_provider_model_without_secrets(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "super-secret-gemini-key")
    router = ModelRouter.from_env()
    status = router.status()
    assert status["provider"] and status["model"]
    assert "super-secret-gemini-key" not in json.dumps(status, ensure_ascii=False)
    assert all("super-secret-gemini-key" not in str(v) for v in status.values())

    def ok_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        return "تمام"

    monkeypatch.setattr(router, "_request", ok_request)
    info = router.complete_with_info([{"role": "user", "content": "hi"}], purpose="research")
    assert info["provider"] == router.provider and info["model"] == router.model
    assert "super-secret-gemini-key" not in json.dumps(info, ensure_ascii=False)


@pytest.mark.parametrize(
    ("provider", "key_env", "model", "endpoint"),
    [
        ("deepseek", "DEEPSEEK_API_KEY", "deepseek-flash", "https://api.deepseek.com"),
        ("mistral", "MISTRAL_API_KEY", "mistral-small-latest", "https://api.mistral.ai/openai/v1"),
        ("qwen", "DASHSCOPE_API_KEY", "qwen4-max", "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"),
    ],
)
def test_new_first_class_provider_defaults_and_missing_keys(monkeypatch, provider, key_env, model, endpoint):
    monkeypatch.delenv(key_env, raising=False)
    router = ModelRouter(provider)
    assert router.provider == provider
    assert router.model == model
    assert router.endpoint == endpoint
    assert router.api_key_env == key_env
    assert router.is_ready("chat") is False


@pytest.mark.parametrize(
    ("provider", "key_env", "endpoint"),
    [
        ("deepseek", "DEEPSEEK_API_KEY", "https://api.deepseek.com/chat/completions"),
        ("mistral", "MISTRAL_API_KEY", "https://api.mistral.ai/openai/v1/chat/completions"),
        ("qwen", "DASHSCOPE_API_KEY", "https://dashscope-intl.aliyuncs.com/compatible-mode/v1/chat/completions"),
    ],
)
def test_new_first_class_providers_use_openai_compatible_chat(monkeypatch, provider, key_env, endpoint):
    monkeypatch.setenv(key_env, "provider-test-secret")
    router = ModelRouter(provider)
    captured = {}

    def fake_post(url, payload, headers):
        captured.update(url=url, payload=payload, headers=headers)
        return {"choices": [{"message": {"content": "تم"}}]}

    monkeypatch.setattr(router, "_post_json", fake_post)
    result = router.complete_with_info(
        [{"role": "user", "content": "اختبار"}],
        max_tokens=123,
        purpose="research",
    )
    assert result["text"] == "تم"
    assert result["provider"] == provider
    assert captured["url"] == endpoint
    assert captured["payload"]["max_tokens"] == 123
    assert captured["headers"]["Authorization"] == "Bearer provider-test-secret"
    assert "provider-test-secret" not in repr(result)


def test_provider_aliases_and_qwen_workspace_endpoint_override(monkeypatch):
    assert ModelRouter.normalize_provider("deep-seek") == "deepseek"
    assert ModelRouter.normalize_provider("mistralai") == "mistral"
    assert ModelRouter.normalize_provider("dashscope") == "qwen"
    workspace_endpoint = "https://workspace.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1"
    monkeypatch.setenv("LOKY_QWEN_BASE_URL", workspace_endpoint)
    monkeypatch.setenv("DASHSCOPE_API_KEY", "dashscope-secret")
    router = ModelRouter("dashscope")
    assert router.endpoint == workspace_endpoint
    assert router.api_key_env == "DASHSCOPE_API_KEY"
    assert router.is_ready("chat") is True


def test_provider_registry_is_the_single_safe_runtime_catalog():
    catalog = ModelRouter.get_provider_catalog()
    by_id = {entry["provider_id"]: entry for entry in catalog}
    assert set(by_id) == {
        "gemini", "groq", "openai", "anthropic", "ollama",
        "nvidia", "deepseek", "mistral", "qwen",
    }
    assert by_id["gemini"]["capabilities"]["image_input"] is True
    assert ModelRouter.supports_capability("gemini", "image_input") is True
    assert ModelRouter.providers_for_capability("image_input") == ["gemini", "deepseek"]
    assert ModelRouter.supports_capability("deepseek", "image_input") is True
    assert by_id["deepseek"]["capabilities"]["native_tool_calls"] is True
    assert ModelRouter.supports_capability("deepseek", "native_tool_calls") is True
    assert ModelRouter.providers_for_capability("streaming") == [
        "gemini", "groq", "openai", "nvidia", "deepseek", "mistral", "qwen",
    ]
    assert by_id["anthropic"]["capabilities"]["streaming"] is False
    assert by_id["ollama"]["capabilities"]["streaming"] is False
    assert all(
        not entry["capabilities"]["native_tool_calls"]
        for entry in catalog if entry["provider_id"] != "deepseek"
    )
    assert all("api_key" not in entry for entry in catalog)
    assert by_id["mistral"]["protocol"] == "openai-compatible-chat"
    assert "preview" in by_id["mistral"]["note"]


def test_new_provider_fallback_is_explicit_and_preserves_primary(monkeypatch):
    monkeypatch.setenv("LOKY_PROVIDER", "deepseek")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "deepseek-secret")
    monkeypatch.setenv("MISTRAL_API_KEY", "mistral-secret")
    monkeypatch.setenv("LOKY_PROVIDER_FALLBACKS", "mistral")
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "0")
    router = ModelRouter.from_env()
    calls = []

    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        calls.append(provider)
        if provider == "deepseek":
            raise ModelRouterError("HTTP 429: rate limit")
        return "Mistral fallback"

    monkeypatch.setattr(router, "_request", fake_request)
    result = router.complete_with_info(
        [{"role": "user", "content": "اختبار"}],
        purpose="research",
    )
    assert router.provider == "deepseek"
    assert result["provider"] == "mistral"
    assert result["fallback_used"] is True
    assert calls == ["deepseek", "mistral"]
    assert "deepseek-secret" not in repr(result)
    assert "mistral-secret" not in repr(result)


def test_all_new_provider_keys_are_redacted_from_errors(monkeypatch):
    secrets = {
        "DEEPSEEK_API_KEY": "deepseek-sensitive",
        "MISTRAL_API_KEY": "mistral-sensitive",
        "DASHSCOPE_API_KEY": "dashscope-sensitive",
    }
    for env_name, secret in secrets.items():
        monkeypatch.setenv(env_name, secret)
    router = ModelRouter("deepseek")
    safe = router._safe_error(RuntimeError("credentials " + " ".join(secrets.values())))
    for secret in secrets.values():
        assert secret not in safe
    assert safe.count("[REDACTED]") == len(secrets)


class _FakeSSEStream:
    def __init__(self, payload: bytes):
        import io
        self._stream = io.BytesIO(payload)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        self._stream.close()

    def readline(self, limit=-1):
        return self._stream.readline(limit)


def test_post_sse_parses_data_events_and_requires_done(monkeypatch):
    import urllib.request

    router = ModelRouter("deepseek")
    stream = _FakeSSEStream(
        b": keep-alive\n"
        b"data: {\"choices\":[{\"delta\":{\"content\":\"Hello\"}}]}\n\n"
        b"data: {\"choices\":[{\"delta\":{\"content\":\" world\"}}]}\n\n"
        b"data: [DONE]\n\n"
    )
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_args, **_kwargs: stream)
    events = []
    count = router._post_sse(
        "https://provider.example/chat/completions",
        {"stream": True},
        {},
        events.append,
    )
    assert count == 2
    assert len(events) == 2


def test_openai_compatible_stream_emits_only_visible_text(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "stream-secret")
    router = ModelRouter("deepseek")
    captured = {}
    chunks = [
        {"choices": [{"delta": {"reasoning_content": "hidden"}}]},
        {"choices": [{"delta": {"content": "مرحب"}}]},
        {"choices": [{"delta": {"content": "ًا"}}]},
    ]

    def fake_sse(url, payload, headers, on_event, *, require_done=True):
        captured.update(url=url, payload=payload, headers=headers, require_done=require_done)
        for chunk in chunks:
            on_event(chunk)
        return len(chunks)

    monkeypatch.setattr(router, "_post_sse", fake_sse)
    deltas = []
    answer = router._request(
        "deepseek", "deepseek-flash", "https://api.deepseek.com",
        "stream-secret", [{"role": "user", "content": "اختبار"}], 0.2, 256,
        on_delta=deltas.append,
    )
    assert answer == "مرحبًا"
    assert "".join(deltas) == answer
    assert captured["payload"]["stream"] is True
    assert captured["require_done"] is True
    assert "hidden" not in "".join(deltas)
    assert captured["headers"]["Authorization"] == "Bearer stream-secret"


def test_gemini_stream_uses_sse_and_ignores_thought_parts(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-stream-secret")
    router = ModelRouter("gemini")
    captured = {}
    def fake_sse(url, payload, headers, on_event, *, require_done=True):
        captured.update(url=url, payload=payload, headers=headers, require_done=require_done)
        on_event({"candidates": [{"content": {"parts": [
            {"text": "private thought", "thought": True},
            {"text": "الإجابة "},
        ]}}]})
        on_event({"candidates": [{"content": {"parts": [
            {"text": "وصلت"}
        ]}, "finishReason": "STOP"}]})
        return 2
    monkeypatch.setattr(router, "_post_sse", fake_sse)
    deltas = []
    answer = router._request(
        "gemini", router.model, router.endpoint, "gemini-stream-secret",
        [{"role": "user", "content": "اختبار"}], 0.2, 256,
        on_delta=deltas.append,
    )
    assert answer == "الإجابة وصلت"
    assert "".join(deltas) == answer
    assert ":streamGenerateContent?alt=sse" in captured["url"]
    assert captured["require_done"] is False
    assert "private thought" not in answer


def test_streamed_completion_resets_partial_output_before_fallback(monkeypatch):
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "5")
    monkeypatch.setenv("LOKY_PROVIDER_FALLBACKS", "mistral")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "deepseek-stream-secret")
    monkeypatch.setenv("MISTRAL_API_KEY", "mistral-stream-secret")
    router = ModelRouter("deepseek", fallbacks=["mistral"])
    calls = []

    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens,
                     on_delta=None, on_reset=None):
        calls.append(provider)
        if provider == "deepseek":
            on_delta("جزء غير مكتمل")
            raise ModelRouterError("stream disconnected")
        on_delta("الرد ")
        on_delta("الاحتياطي")
        return "الرد الاحتياطي"

    monkeypatch.setattr(router, "_request", fake_request)
    visible = []
    resets = []
    result = router.complete_with_info(
        [{"role": "user", "content": "اختبار"}],
        purpose="chat",
        on_delta=visible.append,
        on_reset=lambda: (resets.append(True), visible.clear()),
    )
    assert calls == ["deepseek", "mistral"]
    assert resets == [True]
    assert result["provider"] == "mistral"
    assert result["fallback_used"] is True
    assert "".join(visible) == "الرد الاحتياطي"


def test_provider_streaming_capabilities_match_implemented_adapters():
    catalog = ModelRouter.get_provider_catalog()
    by_id = {entry["provider_id"]: entry for entry in catalog}
    for provider in ("gemini", "groq", "openai", "nvidia", "deepseek", "mistral", "qwen"):
        assert by_id[provider]["capabilities"]["streaming"] is True
    for provider in ("anthropic", "ollama"):
        assert by_id[provider]["capabilities"]["streaming"] is False

def test_post_sse_rejects_stream_without_done(monkeypatch):
    import urllib.request

    router = ModelRouter("deepseek")
    stream = _FakeSSEStream(
        b'data: {"choices":[{"delta":{"content":"partial"}}]}\n\n'
    )
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_args, **_kwargs: stream)
    with pytest.raises(ModelRouterError, match="علامة اكتمال"):
        router._post_sse(
            "https://provider.example/chat/completions",
            {"stream": True},
            {},
            lambda _event: None,
            require_done=True,
        )


def test_post_sse_rejects_oversized_event_line(monkeypatch):
    import urllib.request

    router = ModelRouter("deepseek")
    stream = _FakeSSEStream(b"data: " + (b"x" * 70_000) + b"\n\n")
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_args, **_kwargs: stream)
    with pytest.raises(ModelRouterError, match="طول السطر"):
        router._post_sse(
            "https://provider.example/chat/completions",
            {"stream": True},
            {},
            lambda _event: None,
        )


def test_deepseek_native_tool_calls_are_sent_and_normalized(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "deepseek-native-secret")
    router = ModelRouter("deepseek")
    captured = {}

    def fake_post(url, payload, headers):
        captured.update(url=url, payload=payload, headers=headers)
        return {
            "choices": [{
                "finish_reason": "tool_calls",
                "message": {
                    "content": None,
                    "tool_calls": [
                        {
                            "id": "call-1",
                            "type": "function",
                            "function": {"name": "lookup", "arguments": '{"query":"VEIO"}'},
                        },
                        {
                            "id": "call-2",
                            "type": "function",
                            "function": {"name": "calculate", "arguments": '{"expression":"2+2"}'},
                        },
                    ],
                },
            }]
        }

    monkeypatch.setattr(router, "_post_json", fake_post)
    tools = [
        {"type": "function", "function": {
            "name": "lookup", "description": "Lookup a thing.",
            "parameters": {"type": "object", "properties": {"query": {"type": "string"}},
                           "required": ["query"], "additionalProperties": False},
        }},
        {"type": "function", "function": {
            "name": "calculate", "description": "Calculate a value.",
            "parameters": {"type": "object", "properties": {"expression": {"type": "string"}},
                           "required": ["expression"], "additionalProperties": False},
        }},
    ]
    result = router.complete(
        [{"role": "user", "content": "look up and calculate"}],
        purpose="agent", tools=tools, tool_choice="auto",
    )
    parsed = json.loads(result)
    assert parsed == {"tools": [
        {"tool": "lookup", "args": {"query": "VEIO"}},
        {"tool": "calculate", "args": {"expression": "2+2"}},
    ]}
    assert captured["url"] == "https://api.deepseek.com/chat/completions"
    assert captured["payload"]["tools"] == tools
    assert captured["payload"]["tool_choice"] == "auto"
    assert captured["payload"]["thinking"] == {"type": "disabled"}
    assert captured["headers"]["Authorization"] == "Bearer deepseek-native-secret"
    assert "deepseek-native-secret" not in result


def test_deepseek_image_payload_uses_supported_inline_image_url(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "deepseek-vision-secret")
    router = ModelRouter("deepseek")
    captured = {}

    def fake_post(url, payload, headers):
        captured.update(payload=payload)
        return {"choices": [{"message": {"content": "صورة واضحة"}}]}

    monkeypatch.setattr(router, "_post_json", fake_post)
    import base64
    encoded_png = base64.b64encode(_deepseek_test_png()).decode("ascii")
    answer = router.complete(
        [{"role": "user", "content": "حلل الصورة", "images": [
            {"mime": "image/gif", "data": encoded_png},
        ]}],
        purpose="vision",
    )
    assert answer == "صورة واضحة"
    content = captured["payload"]["messages"][0]["content"]
    assert content[0] == {"type": "text", "text": "حلل الصورة"}
    assert content[1] == {
        "type": "image_url",
        "image_url": {"url": f"data:image/png;base64,{encoded_png}"},
    }
    assert "images" not in captured["payload"]["messages"][0]


def test_deepseek_vision_rejects_pro_model_override(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "deepseek-vision-secret")
    router = ModelRouter("deepseek", model="deepseek-v4-pro")
    called = []
    monkeypatch.setattr(router, "_post_json", lambda *args, **kwargs: called.append(True))
    with pytest.raises(ModelRouterError, match="فهم الصور غير متاح"):
        router.complete(
            [{"role": "user", "content": "حلل", "images": [{"mime": "image/jpeg", "data": "AQID"}]}],
            purpose="vision",
        )
    assert called == []


def test_deepseek_malformed_native_tool_arguments_fail_closed(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "deepseek-native-secret")
    router = ModelRouter("deepseek")
    monkeypatch.setattr(router, "_post_json", lambda *args, **kwargs: {
        "choices": [{"finish_reason": "tool_calls", "message": {
            "tool_calls": [{"function": {"name": "lookup", "arguments": "{not-json"}}],
        }}]
    })
    with pytest.raises(ModelRouterError, match="ليست JSON صالحًا"):
        router.complete(
            [{"role": "user", "content": "lookup"}],
            purpose="agent",
            tools=[{"type": "function", "function": {
                "name": "lookup", "description": "Lookup.",
                "parameters": {"type": "object", "properties": {}},
            }}],
        )


def test_deepseek_image_input_rejects_invalid_base64_and_private_urls():
    invalid_payloads = [
        {"mime": "image/png", "data": "AQ=!"},  # invalid alphabet / padding
        {"mime": "image/png", "data": "A==="},  # invalid padding position
    ]
    for image in invalid_payloads:
        with pytest.raises(ModelRouterError, match="Base64 غير صالحة"):
            ModelRouter._deepseek_messages([
                {"role": "user", "content": "image", "images": [image]}
            ])

    for url in (
        "http://images.example.com/photo.png",
        "https://127.0.0.1/private.png",
        "https://localhost/image.png",
        "https://user:password@images.example.com/photo.png",
    ):
        with pytest.raises(ModelRouterError, match="HTTPS عام"):
            ModelRouter._deepseek_messages([
                {"role": "user", "content": "image", "images": [{"url": url}]}
            ])


def test_deepseek_image_input_rejects_non_user_attachment_roles():
    with pytest.raises(ModelRouterError, match="رسالة المستخدم فقط"):
        ModelRouter._deepseek_messages([
            {"role": "assistant", "content": "image", "images": [
                {"mime": "image/png", "data": "AQID"}
            ]}
        ])


def test_http_error_classification_is_precise():
    assert ModelRouter._is_provider_auth_error("HTTP 401: bad key") is True
    assert ModelRouter._is_provider_auth_error("HTTP 403: forbidden") is True
    assert ModelRouter._is_provider_auth_error("HTTP 429: rate limited") is False
    assert ModelRouter._is_provider_auth_error("HTTP 500: server error") is False
    assert ModelRouter._is_provider_auth_error("HTTP 503: unavailable") is False
    assert ModelRouter._is_overload("HTTP 429: rate limited") is True
    assert ModelRouter._is_overload("HTTP 503: unavailable") is True
    assert ModelRouter._is_overload("HTTP 500: server error") is False
    assert ModelRouter._is_overload("HTTP 401: bad key") is False


def test_last_call_summary_reports_provider_model_and_attempts(monkeypatch):
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "0")
    router = ModelRouter.from_env()
    router.provider = "groq"
    router.model = "llama-test"
    router.fallbacks = ["gemini"]
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    calls = {"n": 0}

    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        calls["n"] += 1
        if provider == "groq":
            raise ModelRouterError("HTTP 401 unauthorized")
        return "رد البديل"

    with patch.object(router, "_request", side_effect=fake_request):
        info = router.complete_with_info(
            [{"role": "user", "content": "سلام"}], purpose="reasoning")
        assert info["provider"] == "gemini" and info["fallback_used"] is True

    summary = router.last_call_summary()
    assert summary["provider"] == "gemini" and summary["ok"] is True
    assert summary["fallback_used"] is True
    assert [a["provider"] for a in summary["attempts"]] == ["groq", "gemini"]
    assert any(a["error"] for a in summary["attempts"])  # فشل groq موثق
    assert all("test-key" not in json.dumps(a) for a in summary["attempts"])



def test_last_call_summary_before_any_call_is_honest(monkeypatch):
    router = ModelRouter.from_env()
    summary = router.last_call_summary()
    assert summary["ok"] is False
    assert summary["attempts"] == [] and summary["total_seconds"] is None

def test_deepseek_json_object_mode_sets_response_format_and_validates_output(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "deepseek-json-test-secret")
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "0")
    router = ModelRouter("deepseek")
    captured = {}

    def fake_post(url, payload, headers):
        captured.update(url=url, payload=payload, headers=headers)
        return {"choices": [{"message": {"content": '{"answer":"تمام","count":2}'}}]}

    monkeypatch.setattr(router, "_post_json", fake_post)
    result = router.complete_with_info(
        [
            {"role": "system", "content": "Return a JSON object."},
            {"role": "user", "content": "Reply as JSON with answer and count."},
        ],
        max_tokens=256,
        response_format={"type": "json_object"},
    )

    assert json.loads(result["text"]) == {"answer": "تمام", "count": 2}
    assert captured["url"] == "https://api.deepseek.com/chat/completions"
    assert captured["payload"]["response_format"] == {"type": "json_object"}
    assert captured["payload"]["max_tokens"] == 256
    assert captured["headers"]["Authorization"] == "Bearer deepseek-json-test-secret"
    assert "deepseek-json-test-secret" not in repr(result)


def test_deepseek_json_object_mode_rejects_blank_or_invalid_json(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "deepseek-json-test-secret")
    router = ModelRouter("deepseek")
    monkeypatch.setattr(router, "_post_json", lambda *_args, **_kwargs: {
        "choices": [{"message": {"content": "   "}}]
    })
    with pytest.raises(ModelRouterError, match="returned empty content"):
        router.complete(
            [{"role": "user", "content": "Return JSON."}],
            response_format={"type": "json_object"},
        )

    monkeypatch.setattr(router, "_post_json", lambda *_args, **_kwargs: {
        "choices": [{"message": {"content": "not json"}}]
    })
    with pytest.raises(ModelRouterError, match="invalid JSON"):
        router.complete(
            [{"role": "user", "content": "Return JSON."}],
            response_format={"type": "json_object"},
        )


def test_deepseek_json_object_mode_rejects_other_shapes_and_tool_mix(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "deepseek-json-test-secret")
    router = ModelRouter("deepseek")
    called = []
    monkeypatch.setattr(router, "_post_json", lambda *args, **kwargs: called.append(args))
    with pytest.raises(ModelRouterError, match="only response_format"):
        router.complete(
            [{"role": "user", "content": "Return JSON."}],
            response_format={"type": "json_schema", "json_schema": {"name": "x"}},
        )
    with pytest.raises(ModelRouterError, match="separate turns"):
        router.complete(
            [{"role": "user", "content": "Return JSON."}],
            tools=[{"type": "function", "function": {"name": "lookup"}}],
            response_format={"type": "json_object"},
        )
    assert called == []


def test_deepseek_json_object_mode_does_not_fallback_to_mistral_without_deepseek_key(monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.setenv("MISTRAL_API_KEY", "mistral-test-secret")
    router = ModelRouter("deepseek", fallbacks=["mistral"])
    with pytest.raises(ModelRouterError, match="only for a configured DeepSeek"):
        router.complete(
            [{"role": "user", "content": "Return JSON."}],
            response_format={"type": "json_object"},
        )


def test_deepseek_registry_announces_json_object_structured_output():
    catalog = {row["provider_id"]: row for row in ModelRouter.get_provider_catalog()}
    assert catalog["deepseek"]["capabilities"]["structured_output"] is True
    assert all(
        not catalog[provider]["capabilities"]["structured_output"]
        for provider in ("gemini", "groq", "openai", "anthropic", "ollama", "nvidia", "mistral", "qwen")
    )

def test_deepseek_json_object_mode_rejects_non_object_json_and_native_tool_calls(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "deepseek-json-test-secret")
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "0")
    router = ModelRouter("deepseek")
    monkeypatch.setattr(router, "_post_json", lambda *_args, **_kwargs: {
        "choices": [{"message": {"content": "[1,2,3]"}}]
    })
    with pytest.raises(ModelRouterError, match="top-level JSON object"):
        router.complete(
            [{"role": "user", "content": "Return a JSON object."}],
            response_format={"type": "json_object"},
        )

    monkeypatch.setattr(router, "_post_json", lambda *_args, **_kwargs: {
        "choices": [{
            "message": {
                "content": None,
                "tool_calls": [{
                    "type": "function",
                    "function": {"name": "lookup", "arguments": "{}"},
                }],
            },
            "finish_reason": "tool_calls",
        }]
    })
    with pytest.raises(ModelRouterError, match="unexpectedly returned tool calls"):
        router.complete(
            [{"role": "user", "content": "Return a JSON object."}],
            response_format={"type": "json_object"},
        )

def test_deepseek_json_object_mode_requires_json_word_before_network(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "deepseek-json-test-secret")
    router = ModelRouter("deepseek")
    requests = []
    monkeypatch.setattr(router, "_post_json", lambda *args, **kwargs: requests.append(args))
    with pytest.raises(ModelRouterError, match="requires the word JSON"):
        router.complete(
            [{"role": "user", "content": "Return a structured object with answer and count."}],
            response_format={"type": "json_object"},
        )
    assert requests == []


def test_deepseek_json_word_in_text_part_satisfies_json_mode_prompt_requirement(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "deepseek-json-test-secret")
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "0")
    router = ModelRouter("deepseek")
    captured = {}
    monkeypatch.setattr(router, "_post_json", lambda url, payload, headers: (
        captured.update(url=url, payload=payload, headers=headers)
        or {"choices": [{"message": {"content": '{"ok":true}'}}]}
    ))
    result = router.complete(
        [{"role": "user", "content": [
            {"type": "text", "text": "Return JSON."},
            {"type": "image_url", "image_url": {"url": "https://images.example/photo.png"}},
        ]}],
        response_format={"type": "json_object"},
    )
    assert json.loads(result) == {"ok": True}
    assert captured["payload"]["response_format"] == {"type": "json_object"}

def test_deepseek_json_mode_keyword_in_assistant_history_is_not_enough(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "deepseek-json-test-secret")
    router = ModelRouter("deepseek")
    requests = []
    monkeypatch.setattr(router, "_post_json", lambda *args, **kwargs: requests.append(args))
    with pytest.raises(ModelRouterError, match="requires the word JSON"):
        router.complete(
            [
                {"role": "assistant", "content": "I previously said JSON."},
                {"role": "user", "content": "Return a structured object."},
            ],
            response_format={"type": "json_object"},
        )
    assert requests == []




def test_deepseek_image_input_rejects_unknown_image_bytes():
    with pytest.raises(ModelRouterError, match="لا يطابق صيغة صور"):
        ModelRouter._deepseek_messages([
            {"role": "user", "content": "image", "images": [
                {"mime": "image/png", "data": "AQID"},
            ]}
        ])


def test_deepseek_image_input_enforces_600_image_limit():
    import base64

    encoded_png = base64.b64encode(_deepseek_test_png()).decode("ascii")
    images = [{"mime": "image/png", "data": encoded_png}] * 601
    with pytest.raises(ModelRouterError, match="600"):
        ModelRouter._deepseek_messages([
            {"role": "user", "content": "many images", "images": images},
        ])


def _deepseek_test_png():
    """Create a valid 1x1 RGBA PNG without optional imaging dependencies."""
    import struct
    import zlib

    def chunk(kind, content):
        payload = kind + content
        return (
            struct.pack(">I", len(content))
            + payload
            + struct.pack(">I", zlib.crc32(payload) & 0xFFFFFFFF)
        )

    signature = b"\x89PNG\r\n\x1a\n"
    header = struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0)
    pixels = zlib.compress(b"\x00\x00\x00\x00\x00")
    return signature + chunk(b"IHDR", header) + chunk(b"IDAT", pixels) + chunk(b"IEND", b"")



def test_group_one_model_manager_uses_the_shared_provider_registry(tmp_path):
    manager = GroupOneServices(
        tmp_path,
        foundation=None,
        backup_manager=None,
        profile_manager=None,
    )
    for provider in ModelRouter.PROVIDER_REGISTRY:
        record = manager.add_model(
            provider,
            f"custom-{provider}",
            endpoint="https://custom.example/v1",
            api_key_env="CUSTOM_PROVIDER_API_KEY",
        )
        selected = manager.activate_model(record["id"])
        assert selected["provider"] == provider
        assert selected["endpoint"] == "https://custom.example/v1"
        assert selected["api_key_env"] == "CUSTOM_PROVIDER_API_KEY"
        assert [row for row in manager.list_models() if row.get("active")] == [selected]

    assert manager.clear_active_model() is True
    assert not any(row.get("active") for row in manager.list_models())
    assert manager.clear_active_model() is False
