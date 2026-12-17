# -*- coding: utf-8 -*-
"""اختبارات سياسة إعادة المحاولة لأكواد أخطاء المزودات (النظام 26).

تتحقق من: دقة التصنيف لكل كود (401/403/404/429/500/502/503/timeout/network/...)،
ومطابقة جدول القرار الافتراضي للسلوك المثبت في اختبارات موجّه النماذج القائمة،
وسلوك الـfailover الفعلي داخل complete_with_info مع مزودات مزيفة ترفع أخطاء
حقيقية الصيغة، وتوثيق الكود والقرار في المحاولات والنتيجة والملخص بلا أسرار.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "modules" / "core"))

from lok_model_router import ModelRouter, ModelRouterError
from providers.provider_error_policy import (
    ACTION_NEXT_CANDIDATE,
    ACTION_RETRY_SAME_MODEL,
    ACTION_SKIP_PROVIDER,
    CODE_BAD_GATEWAY,
    CODE_EMPTY_RESPONSE,
    CODE_FORBIDDEN,
    CODE_INVALID_RESPONSE,
    CODE_NETWORK,
    CODE_NOT_FOUND,
    CODE_RATE_LIMITED,
    CODE_SERVER_ERROR,
    CODE_SERVICE_UNAVAILABLE,
    CODE_TIMEOUT,
    CODE_UNAUTHORIZED,
    CODE_UNKNOWN,
    REPORTED_CODE_ORDER,
    ProviderRetryPolicy,
    classify_provider_error,
    describe_policy,
)


@pytest.fixture(autouse=True)
def _clean_dead_models():
    """قائمة النماذج الميتة سمة صنف مشتركة — تُنظف قبل وبعد كل اختبار."""
    ModelRouter._dead_models.clear()
    yield
    ModelRouter._dead_models.clear()


# -------------------------------------------------------------- التصنيف ----
@pytest.mark.parametrize(("message", "expected"), [
    ("HTTP 401: invalid api key", CODE_UNAUTHORIZED),
    ("HTTP 403: permission denied for this key", CODE_FORBIDDEN),
    ("HTTP 404: model no longer available", CODE_NOT_FOUND),
    ("HTTP 429: rate limited", CODE_RATE_LIMITED),
    ("HTTP 500: internal server error", CODE_SERVER_ERROR),
    ("HTTP 502: bad gateway", CODE_BAD_GATEWAY),
    ("HTTP 503: service unavailable", CODE_SERVICE_UNAVAILABLE),
    ("HTTP 529: site is overloaded", "529"),
    ("تعذر الاتصال بالمزود: timeout", CODE_TIMEOUT),
    ("<urlopen error timed out>", CODE_TIMEOUT),
    ("TimeoutError: تعدّى ميزانية الرد", CODE_TIMEOUT),
    ("تعذر الاتصال بالمزود: URLError", CODE_NETWORK),
    ("تعذر الاتصال ببث المزود: ConnectionResetError", CODE_NETWORK),
    ("UNAVAILABLE: the model is overloaded", CODE_SERVICE_UNAVAILABLE),
    ("المزود أرجع استجابة فارغة.", CODE_EMPTY_RESPONSE),
    ("اكتمل البث دون نص ظاهر للمستخدم.", CODE_EMPTY_RESPONSE),
    ("استجابة المزود ليست JSON صالحًا.", CODE_INVALID_RESPONSE),
    ("صيغة حدث SSE من مزود النموذج غير متوقعة.", CODE_INVALID_RESPONSE),
    ("رسالة غريبة تمامًا بلا أي علامة معروفة", CODE_UNKNOWN),
    ("", CODE_UNKNOWN),
])
def test_classification_is_precise_per_code(message, expected):
    assert classify_provider_error(message) == expected


def test_classification_order_keeps_auth_above_transient_words():
    # كود HTTP الصريح يسبق أي كلمات ازدحام داخل الرسالة — قرار 401/403 تخطٍّ دائم.
    assert classify_provider_error("HTTP 401: high demand quota") == CODE_UNAUTHORIZED
    assert classify_provider_error("HTTP 403: service unavailable for this key") == CODE_FORBIDDEN


def test_classification_timeout_wins_over_network_markers():
    # «تعذر الاتصال بالمزود: timeout» تحمل علامتي شبكة ومهلة — المهلة أخص فتكسب.
    assert classify_provider_error("تعذر الاتصال بالمزود: timeout") == CODE_TIMEOUT


# ---------------------------------------------------------------- السياسة ---
def test_policy_defaults_match_the_documented_behaviour():
    policy = ProviderRetryPolicy()
    assert policy.action_for(CODE_UNAUTHORIZED).action == ACTION_SKIP_PROVIDER
    assert policy.action_for(CODE_FORBIDDEN).action == ACTION_SKIP_PROVIDER
    assert policy.action_for(CODE_UNAUTHORIZED).max_retries == 0
    for code in (CODE_RATE_LIMITED, CODE_SERVER_ERROR, CODE_BAD_GATEWAY,
                 CODE_TIMEOUT, CODE_NETWORK, CODE_EMPTY_RESPONSE,
                 CODE_INVALID_RESPONSE, CODE_UNKNOWN):
        action = policy.action_for(code)
        assert action.action == ACTION_NEXT_CANDIDATE
        assert action.max_retries == 0
        assert action.delay_seconds == 0.0
    overload = policy.action_for(CODE_SERVICE_UNAVAILABLE)
    assert overload.action == ACTION_RETRY_SAME_MODEL
    assert overload.max_retries == 1
    assert overload.delay_seconds == pytest.approx(1.5)
    not_found = policy.action_for(CODE_NOT_FOUND)
    assert not_found.action == ACTION_NEXT_CANDIDATE
    assert not_found.mark_dead is True


def test_policy_unknown_http_code_falls_back_to_next_candidate():
    policy = ProviderRetryPolicy()
    action = policy.action_for("529")
    assert action.action == ACTION_NEXT_CANDIDATE
    assert action.mark_dead is False
    assert action.max_retries == 0


def test_policy_code_summary_is_complete_arabic_and_secret_free():
    policy = ProviderRetryPolicy()
    summary = policy.code_summary()
    assert set(REPORTED_CODE_ORDER) <= set(summary)
    for entry in summary.values():
        assert entry["action"] in (ACTION_RETRY_SAME_MODEL, ACTION_NEXT_CANDIDATE, ACTION_SKIP_PROVIDER)
        assert entry["action_label"].strip()
        assert entry["note"].strip()
        assert entry["delay_seconds"] >= 0.0
        assert entry["max_retries"] >= 0
    dumped = json.dumps(summary, ensure_ascii=False)
    assert "sk-" not in dumped
    assert "api_key" not in dumped


def test_policy_from_env_reads_valid_overrides_and_rejects_bad_ones():
    good = ProviderRetryPolicy.from_env({
        "LOKY_RETRY_DELAY_503": "2.5",
        "LOKY_RETRY_COUNT_503": "2",
        "LOKY_RETRY_DELAY_500": "0.5",
        "LOKY_RETRY_COUNT_500": "1",
    })
    assert good.action_for(CODE_SERVICE_UNAVAILABLE).delay_seconds == pytest.approx(2.5)
    assert good.action_for(CODE_SERVICE_UNAVAILABLE).max_retries == 2
    assert good.action_for(CODE_SERVER_ERROR).delay_seconds == pytest.approx(0.5)
    assert good.action_for(CODE_SERVER_ERROR).max_retries == 1

    bad = ProviderRetryPolicy.from_env({
        "LOKY_RETRY_DELAY_503": "abc",
        "LOKY_RETRY_COUNT_503": "-3",
        "LOKY_RETRY_DELAY_500": "-1",
        "LOKY_RETRY_COUNT_500": "x",
    })
    assert bad.action_for(CODE_SERVICE_UNAVAILABLE).delay_seconds == pytest.approx(1.5)
    assert bad.action_for(CODE_SERVICE_UNAVAILABLE).max_retries == 1
    assert bad.action_for(CODE_SERVER_ERROR).delay_seconds == 0.0
    assert bad.action_for(CODE_SERVER_ERROR).max_retries == 0


def test_describe_policy_is_arabic_and_covers_key_codes():
    text = describe_policy(ProviderRetryPolicy())
    assert "سياسة إعادة المحاولة" in text
    for code in (CODE_UNAUTHORIZED, CODE_FORBIDDEN, CODE_RATE_LIMITED,
                 CODE_SERVER_ERROR, CODE_SERVICE_UNAVAILABLE, CODE_TIMEOUT):
        assert code in text
    assert "إعادة على نفس النموذج" in text
    assert "تخطي المزود" in text


# ----------------------------------------------- دمج موجّه النماذج الفعلي --
def _sequential_router(monkeypatch, primary, fallbacks):
    """موجّه بمسار التسلسل (purpose ليس chat فلا سباق) ومفاتيح مزيفة للخطة."""
    monkeypatch.delenv("LOKY_TASK_PROVIDER_MAP", raising=False)
    monkeypatch.delenv("LOKY_REPLY_BUDGET", raising=False)
    return ModelRouter(primary, fallbacks=fallbacks)


def test_401_skips_provider_models_and_records_the_code(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    monkeypatch.setenv("GROQ_API_KEY", "groq-secret")
    monkeypatch.setenv("LOKY_GEMINI_FALLBACK_MODELS", "gemini-alt-1,gemini-alt-2")
    router = _sequential_router(monkeypatch, "gemini", ["groq"])
    calls = []

    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        calls.append((provider, model))
        if provider == "gemini":
            raise ModelRouterError("HTTP 401: invalid api key")
        return "بديل groq نجح"

    monkeypatch.setattr(router, "_request", fake_request)
    result = router.complete_with_info(
        [{"role": "user", "content": "مرحبًا"}], purpose="research")

    assert result["text"] == "بديل groq نجح"
    # المزود والنموذج الفعليان في النتيجة.
    assert result["provider"] == "groq"
    assert result["model"] == router.DEFAULTS["groq"][0]
    # تخطي بقية موديلات المزود عند 401: محاولة واحدة على gemini ثم groq.
    assert calls == [("gemini", router.model), ("groq", router.DEFAULTS["groq"][0])]
    assert result["error_codes"] == [CODE_UNAUTHORIZED]
    summary = router.last_call_summary()
    assert [a["code"] for a in summary["attempts"]] == [CODE_UNAUTHORIZED, ""]
    assert summary["attempts"][0]["policy"] == ACTION_SKIP_PROVIDER
    assert summary["error_codes"] == [CODE_UNAUTHORIZED]


def test_403_records_skip_policy_and_uses_configured_fallback(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "groq-secret")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    router = _sequential_router(monkeypatch, "groq", ["gemini"])
    calls = []

    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        calls.append(provider)
        if provider == "groq":
            raise ModelRouterError("HTTP 403: permission denied for this key")
        return "جواب gemini"

    monkeypatch.setattr(router, "_request", fake_request)
    result = router.complete_with_info([{"role": "user", "content": "سلام"}], purpose="research")

    assert result["provider"] == "gemini"
    assert calls == ["groq", "gemini"]
    assert result["error_codes"] == [CODE_FORBIDDEN]
    attempts = router.last_call_summary()["attempts"]
    assert attempts[0]["code"] == CODE_FORBIDDEN
    assert attempts[0]["policy"] == ACTION_SKIP_PROVIDER


def test_429_moves_to_next_candidate_immediately(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "groq-secret")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    router = _sequential_router(monkeypatch, "groq", ["gemini"])
    calls = []

    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        calls.append(provider)
        if provider == "groq":
            raise ModelRouterError("HTTP 429: rate limited")
        return "جواب بعد 429"

    monkeypatch.setattr(router, "_request", fake_request)
    result = router.complete_with_info([{"role": "user", "content": "سلام"}], purpose="research")

    assert result["provider"] == "gemini"
    # بلا إعادة على نفس الموديل عند 429 — انتقال فوري كما تثبت الاختبارات القائمة.
    assert calls == ["groq", "gemini"]
    assert result["error_codes"] == [CODE_RATE_LIMITED]


def test_500_moves_to_next_candidate_without_same_model_retry(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "groq-secret")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    router = _sequential_router(monkeypatch, "groq", ["gemini"])
    calls = []

    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        calls.append(provider)
        if provider == "groq":
            raise ModelRouterError("HTTP 500: internal server error")
        return "جواب بعد 500"

    monkeypatch.setattr(router, "_request", fake_request)
    result = router.complete_with_info([{"role": "user", "content": "سلام"}], purpose="research")

    assert result["provider"] == "gemini"
    assert calls == ["groq", "gemini"]
    assert result["error_codes"] == [CODE_SERVER_ERROR]


def test_503_retries_same_model_once_per_policy_then_succeeds(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "groq-secret")
    router = _sequential_router(monkeypatch, "groq", [])
    router.retry_policy = ProviderRetryPolicy(delay_overload=0.0)  # بلا مهلة في الاختبار
    calls = []

    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        calls.append(model)
        if len(calls) == 1:
            raise ModelRouterError("HTTP 503: service unavailable")
        return "نجحت المحاولة الثانية"

    monkeypatch.setattr(router, "_request", fake_request)
    result = router.complete_with_info([{"role": "user", "content": "سلام"}], purpose="research")

    assert result["text"] == "نجحت المحاولة الثانية"
    assert result["provider"] == "groq"
    assert calls == [router.model, router.model]  # نفس النموذج مرة واحدة إضافية فقط
    summary = router.last_call_summary()
    assert [a["code"] for a in summary["attempts"]] == [CODE_SERVICE_UNAVAILABLE, ""]
    assert summary["attempts"][0]["policy"] == ACTION_RETRY_SAME_MODEL
    assert result["error_codes"] == [CODE_SERVICE_UNAVAILABLE]


def test_timeout_moves_to_next_candidate_and_records_code(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "groq-secret")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    router = _sequential_router(monkeypatch, "groq", ["gemini"])
    calls = []

    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        calls.append(provider)
        if provider == "groq":
            raise ModelRouterError("تعذر الاتصال بالمزود: timeout")
        return "جواب بعد مهلة"

    monkeypatch.setattr(router, "_request", fake_request)
    result = router.complete_with_info([{"role": "user", "content": "سلام"}], purpose="research")

    assert result["provider"] == "gemini"
    assert calls == ["groq", "gemini"]
    assert result["error_codes"] == [CODE_TIMEOUT]
    assert router.last_call_summary()["attempts"][0]["code"] == CODE_TIMEOUT


def test_404_marks_model_dead_per_policy_and_falls_through(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    monkeypatch.setenv("GROQ_API_KEY", "groq-secret")
    monkeypatch.setenv("LOKY_GEMINI_FALLBACK_MODELS", "gemini-alt-1")
    router = _sequential_router(monkeypatch, "gemini", ["groq"])
    calls = []

    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        calls.append((provider, model))
        if provider == "gemini":
            raise ModelRouterError("HTTP 404: model no longer available")
        return "بديل groq بعد 404"

    monkeypatch.setattr(router, "_request", fake_request)
    result = router.complete_with_info([{"role": "user", "content": "سلام"}], purpose="research")

    assert result["provider"] == "groq"
    assert ("gemini", router.model) in ModelRouter._dead_models
    assert ("gemini", "gemini-alt-1") in ModelRouter._dead_models
    assert result["error_codes"] == [CODE_NOT_FOUND, CODE_NOT_FOUND]


def test_summary_and_result_never_leak_the_api_keys(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "groq-super-secret")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    router = _sequential_router(monkeypatch, "groq", ["gemini"])

    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        if provider == "groq":
            raise ModelRouterError("HTTP 401: bad key groq-super-secret")
        return "تمام"

    monkeypatch.setattr(router, "_request", fake_request)
    result = router.complete_with_info([{"role": "user", "content": "سلام"}], purpose="research")

    assert result["provider"] == "gemini"
    assert "groq-super-secret" not in json.dumps(result, ensure_ascii=False)
    assert "groq-super-secret" not in json.dumps(router.last_call_summary(), ensure_ascii=False)


def test_race_path_also_records_codes_and_policy(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "groq-secret")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    monkeypatch.setenv("LOKY_HEDGE_DELAY", "0.01")
    router = ModelRouter("groq", fallbacks=["gemini"])

    def fake_request(provider, model, endpoint, key, messages, temperature, max_tokens):
        # سباق البدائل: groq أول المرشحين لكنه يفشل دائمًا — gemini يكسب.
        if provider == "groq":
            raise ModelRouterError("HTTP 429: rate limited")
        return "جيميني كسب السباق"

    monkeypatch.setattr(router, "_request", fake_request)
    # نداء _race مباشرة بنفس توقيعه من complete_with_info لفحص مسار السباق.
    plan = [("groq", router.DEFAULTS["groq"][0], "https://api.groq.example", "k"),
            ("gemini", router.DEFAULTS["gemini"][0], "https://gemini.example", "k")]
    result = router._race(plan, [{"role": "user", "content": "سلام"}], 0.7, 128,
                          "chat", "groq", [], [], time.monotonic(), 3.0)
    assert result["provider"] == "gemini"
    assert result["error_codes"] == [CODE_RATE_LIMITED]
    summary = router.last_call_summary()
    assert any(a["code"] == CODE_RATE_LIMITED for a in summary["attempts"])
    assert any(a["policy"] == ACTION_NEXT_CANDIDATE for a in summary["attempts"])


def test_router_exposes_policy_report_without_calls():
    router = ModelRouter("groq", fallbacks=[])
    text = router.retry_policy_report()
    assert "سياسة إعادة المحاولة" in text
    assert CODE_SERVICE_UNAVAILABLE in text
    # لا نداءات بعد — الملخص يبقى صادقًا كما في اختبارات موجّه النماذج القائمة.
    assert router.last_call_summary()["ok"] is False
    assert router.last_call_summary()["attempts"] == []
