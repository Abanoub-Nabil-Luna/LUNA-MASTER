"""سقف زمن البحث التلقائي: الرد ما يستناش مزود بطيء."""
import time

import lok_web


def test_search_returns_by_the_timeout_even_if_a_provider_hangs(tmp_path, monkeypatch):
    web = lok_web.WebIntelligence(tmp_path)

    def slow(q, n):
        time.sleep(3)
        return []

    def fast(q, n):
        return [{"title": "خبر", "url": "https://example.com/a", "snippet": "نص", "source": "fast"}]
    monkeypatch.setitem(lok_web.PROVIDERS, "slow", ("Slow", slow))
    monkeypatch.setitem(lok_web.PROVIDERS, "fast", ("Fast", fast))
    t0 = time.monotonic()
    data = web.search("اخر اخبار", sources=["slow", "fast"], limit=4, timeout=0.5)
    assert time.monotonic() - t0 < 1.5                       # ما استناش الـ 3 ثواني
    assert data["errors"].get("slow") == "انتهت المهلة" and "fast" in data["sources_used"]


def test_auto_context_uses_short_budgets_and_defaults_stay():
    assert lok_web.WebIntelligence.AUTO_SEARCH_TIMEOUT <= 10 and lok_web.WebIntelligence.AUTO_FETCH_TIMEOUT <= 8
    import inspect
    assert inspect.signature(lok_web.WebIntelligence.search).parameters["timeout"].default == 40
    assert inspect.signature(lok_web.WebIntelligence.fetch_many).parameters["timeout"].default == 45
