"""سرعة الرد: تفكير Gemini، بدائل الموديل عند الزحمة، مهلة المحاولة، وتقرير الزمن."""
import pytest

from lok_model_router import ModelRouter, ModelRouterError

OK = {"candidates": [{"content": {"parts": [{"text": "تمام"}]}}]}


@pytest.fixture
def router(monkeypatch):
    for k in ("LOKY_PROVIDER_FALLBACKS", "LOKY_GEMINI_FALLBACK_MODELS", "LOKY_GEMINI_THINKING", "LOKY_TASK_PROVIDER_MAP"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    r = ModelRouter("gemini")
    return r


def msgs():
    return [{"role": "system", "content": "s"}, {"role": "user", "content": "ازيك"}]


def test_chat_turns_thinking_off_and_remembers_what_worked(router, monkeypatch):
    seen = []
    monkeypatch.setattr(router, "_post_json", lambda url, payload, headers: (seen.append(payload["generationConfig"].get("thinkingConfig")), OK)[1])
    assert router.complete(msgs()) == "تمام"
    assert seen == [{"thinkingBudget": 0}]
    router.complete(msgs())
    assert seen == [{"thinkingBudget": 0}, {"thinkingBudget": 0}]      # مفيش تجارب تاني


def test_falls_through_thinking_variants_when_model_rejects_them(router, monkeypatch):
    seen = []

    def post(url, payload, headers):
        cfg = payload["generationConfig"].get("thinkingConfig")
        seen.append(cfg)
        if cfg and "thinkingBudget" in cfg:
            raise ModelRouterError("HTTP 400: thinking budget not supported")
        return OK
    monkeypatch.setattr(router, "_post_json", post)
    assert router.complete(msgs()) == "تمام"
    assert seen == [{"thinkingBudget": 0}, {"thinkingLevel": "low"}]
    router.complete(msgs())
    assert seen[-1] == {"thinkingLevel": "low"} and len(seen) == 3       # فاكر الصيغة الشغالة


def test_non_thinking_400_is_not_retried_forever(router, monkeypatch):
    calls = []
    monkeypatch.setattr(router, "_post_json", lambda u, p, h: (calls.append(1), (_ for _ in ()).throw(ModelRouterError("HTTP 401: bad key")))[1])
    monkeypatch.setenv("LOKY_GEMINI_FALLBACK_MODELS", "none")
    with pytest.raises(ModelRouterError):
        router.complete(msgs())
    assert len(calls) == 1                                               # خطأ المفتاح مش بيتكرر


def test_other_purposes_keep_default_thinking(router, monkeypatch):
    seen = []
    monkeypatch.setattr(router, "_post_json", lambda u, p, h: (seen.append("thinkingConfig" in p["generationConfig"]), OK)[1])
    router.complete(msgs(), purpose="research")
    assert seen == [False]
    monkeypatch.setenv("LOKY_GEMINI_THINKING", "default")
    router.complete(msgs(), purpose="chat")
    assert seen == [False, False]


def test_overloaded_gemini_model_falls_to_next_fast_model(router, monkeypatch):
    used = []

    def post(url, payload, headers):
        model = url.split("/models/")[1].split(":")[0]
        used.append(model)
        if model == router.model:
            raise ModelRouterError('HTTP 503: {"status": "UNAVAILABLE"}')
        return OK
    monkeypatch.setattr(router, "_post_json", post)
    info = router.complete_with_info(msgs())
    assert info["text"] == "تمام" and info["model"] == "gemini-3.5-flash-lite" and info["model_fallback_used"] is True
    assert info["fallback_used"] is False and used[0] == router.model


def test_model_chain_can_be_configured_or_disabled(router, monkeypatch):
    monkeypatch.setenv("LOKY_GEMINI_FALLBACK_MODELS", "m-a, m-b")
    assert router._model_chain("gemini", "x") == ["x", "m-a", "m-b"]
    monkeypatch.setenv("LOKY_GEMINI_FALLBACK_MODELS", "off")
    assert router._model_chain("gemini", "x") == ["x"]
    assert router._model_chain("openai", "y") == ["y"]


def test_slow_attempt_gets_short_timeout_only_when_there_is_a_backup(router, monkeypatch):
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "0")   # الوضع التسلسلي القديم
    timeouts = []

    def post(url, payload, headers):
        timeouts.append(router._tls.timeout)
        raise ModelRouterError("تعذر الاتصال بالمزود: TimeoutError")
    monkeypatch.setattr(router, "_post_json", post)
    monkeypatch.setenv("LOKY_GEMINI_FALLBACK_MODELS", "backup-model")
    with pytest.raises(ModelRouterError):
        router.complete(msgs())
    assert timeouts[0] == router.ATTEMPT_TIMEOUT and timeouts[-1] == router.timeout   # الأخيرة بمهلتها الكاملة


def test_timing_report_shows_real_numbers_and_slow_hint(router, monkeypatch):
    assert "لسه مفيش" in router.timing_report()
    monkeypatch.setattr(router, "_post_json", lambda u, p, h: OK)
    router.complete(msgs())
    rep = router.timing_report()
    assert "آخر 1 رد ناجح" in rep and "gemini/" in rep and "✓" in rep
    router.timings.append({"time": "10:00:00", "purpose": "chat", "ok": False, "total": 26.0,
                           "attempts": [{"provider": "gemini", "model": "m", "seconds": float(ModelRouter.ATTEMPT_TIMEOUT), "error": "تعذر الاتصال: TimeoutError"}]})
    assert "استنّت لحد المهلة" in router.timing_report()


def test_timings_are_capped(router, monkeypatch):
    monkeypatch.setattr(router, "_post_json", lambda u, p, h: OK)
    for _ in range(45):
        router.complete(msgs())
    assert len(router.timings) == 30


# ---- زحمة 503: إعادة محاولة قصيرة + رسالة مفهومة ----
OVERLOAD = 'HTTP 503: {"error": {"code": 503, "message": "This model is currently experiencing high demand.", "status": "UNAVAILABLE"}}'


def test_overload_is_retried_once_on_same_model(router, monkeypatch):
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "0")
    monkeypatch.setattr(ModelRouter, "OVERLOAD_RETRY_DELAY", 0.01)
    calls = []

    def post(url, payload, headers):
        calls.append(url)
        if len(calls) == 1:
            raise ModelRouterError(OVERLOAD)
        return OK
    monkeypatch.setattr(router, "_post_json", post)
    info = router.complete_with_info(msgs())
    assert info["text"] == "تمام" and len(calls) == 2
    assert not info["model_fallback_used"]            # نجح على نفس الموديل بعد المحاولة التانية


def test_all_overloaded_gives_readable_message_not_raw_json(router, monkeypatch):
    monkeypatch.setattr(ModelRouter, "OVERLOAD_RETRY_DELAY", 0)
    monkeypatch.setattr(router, "_post_json", lambda *a: (_ for _ in ()).throw(ModelRouterError(OVERLOAD)))
    with pytest.raises(ModelRouterError) as e:
        router.complete(msgs())
    msg = str(e.value)
    assert "مزدحم" in msg and "بعد شوية" in msg
    assert "gemini-3.5-flash-lite" in msg                  # البدائل اتجرّبت
    assert "OPENAI" not in msg.split("|")[0]


def test_non_overload_error_is_not_retried(router, monkeypatch):
    monkeypatch.setattr(ModelRouter, "OVERLOAD_RETRY_DELAY", 0.01)
    monkeypatch.setenv("LOKY_GEMINI_FALLBACK_MODELS", "off")
    calls = []

    def post(url, payload, headers):
        calls.append(1)
        raise ModelRouterError("HTTP 401: bad key")
    monkeypatch.setattr(router, "_post_json", post)
    with pytest.raises(ModelRouterError) as e:
        router.complete(msgs())
    assert len(calls) == 1 and "تعذر إكمال الطلب." in str(e.value)


def test_dead_model_404_is_skipped_next_time(router, monkeypatch):
    monkeypatch.setattr(ModelRouter, "_dead_models", set())
    monkeypatch.setenv("LOKY_GEMINI_FALLBACK_MODELS", "old-model,good-model")
    seen = []

    def post(url, payload, headers):
        seen.append(url)
        if "old-model" in url:
            raise ModelRouterError('HTTP 404: {"error": {"message": "This model models/old-model is no longer available to new users", "status": "NOT_FOUND"}}')
        if router.model in url:
            raise ModelRouterError("HTTP 400: nope")
        return OK
    monkeypatch.setattr(router, "_post_json", post)
    assert router.complete(msgs()) == "تمام"
    n = len(seen)
    seen.clear()
    router.complete(msgs())
    assert not any("old-model" in u for u in seen) and n > len(seen)


# ---- سقف 5 ثواني: سباق بين الموديلات ----
import time as _t


def test_slow_primary_loses_race_to_fast_backup_within_budget(router, monkeypatch):
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "5")
    monkeypatch.setenv("LOKY_HEDGE_DELAY", "0.2")
    monkeypatch.setenv("LOKY_GEMINI_FALLBACK_MODELS", "fast-model")

    def post(url, payload, headers):
        if "fast-model" in url:
            return OK
        _t.sleep(3)                       # الأساسي معلّق
        return {"candidates": [{"content": {"parts": [{"text": "متأخر"}]}}]}
    monkeypatch.setattr(router, "_post_json", post)
    t0 = _t.monotonic()
    info = router.complete_with_info(msgs())
    assert info["text"] == "تمام" and info["model"] == "fast-model" and info["model_fallback_used"]
    assert _t.monotonic() - t0 < 1.5


def test_hard_limit_returns_error_on_time(router, monkeypatch):
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "1")
    monkeypatch.setenv("LOKY_REPLY_HARD_LIMIT", "10")
    monkeypatch.setattr(ModelRouter, "_hard_limit", staticmethod(lambda: 1.0))
    monkeypatch.setenv("LOKY_HEDGE_DELAY", "0.2")
    monkeypatch.setattr(router, "_post_json", lambda *a: (_t.sleep(3), OK)[1])
    t0 = _t.monotonic()
    with pytest.raises(ModelRouterError) as e:
        router.complete(msgs())
    assert _t.monotonic() - t0 < 2.0
    assert "ما ردّش خلال 1 ثانية" in str(e.value)


def test_fast_failure_starts_backup_immediately(router, monkeypatch):
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "5")
    monkeypatch.setenv("LOKY_HEDGE_DELAY", "4")        # الـhedge طويل؛ البديل لازم يبدأ بسبب الفشل مش الوقت
    monkeypatch.setenv("LOKY_GEMINI_FALLBACK_MODELS", "backup-model")

    def post(url, payload, headers):
        if "backup-model" in url:
            return OK
        raise ModelRouterError(OVERLOAD)
    monkeypatch.setattr(router, "_post_json", post)
    t0 = _t.monotonic()
    assert router.complete(msgs()) == "تمام"
    assert _t.monotonic() - t0 < 1.0


def test_budget_zero_keeps_old_behaviour(router, monkeypatch):
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "0")
    monkeypatch.setattr(router, "_post_json", lambda *a: OK)
    assert router.complete(msgs()) == "تمام"


def test_slow_network_still_delivers_after_the_5s_target(router, monkeypatch):
    """بطء بعد الـ5 ثواني مش خطأ: الرد الكامل بيوصل."""
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "0.3")
    monkeypatch.setattr(ModelRouter, "_hard_limit", staticmethod(lambda: 10.0))
    monkeypatch.setenv("LOKY_HEDGE_DELAY", "0.1")
    monkeypatch.setenv("LOKY_GEMINI_FALLBACK_MODELS", "off")
    monkeypatch.setattr(router, "_post_json", lambda *a: (_t.sleep(1.0), OK)[1])
    t0 = _t.monotonic()
    assert router.complete(msgs()) == "تمام"
    assert 0.9 < _t.monotonic() - t0 < 3


def test_transient_failures_get_one_more_round(router, monkeypatch):
    monkeypatch.setenv("LOKY_REPLY_BUDGET", "5")
    monkeypatch.setenv("LOKY_GEMINI_FALLBACK_MODELS", "off")
    monkeypatch.setattr(ModelRouter, "_hard_limit", staticmethod(lambda: 30.0))
    calls = []

    def post(url, payload, headers):
        calls.append(1)
        if len(calls) < 2:
            raise ModelRouterError(OVERLOAD)
        return OK
    monkeypatch.setattr(router, "_post_json", post)
    assert router.complete(msgs()) == "تمام" and len(calls) == 2
