"""Offline tests for VEIO-native deep research (no live network)."""
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from loky_deep_research import DeepResearchEngine, DeepResearchError


class FakeWeb:
    llm = object()

    def __init__(self):
        self.queries = []
        self.prompts = []
        self.logged = []
        self.synthesis_count = 0

    def _ask(self, system, user, max_tokens):
        self.prompts.append((system, user, max_tokens))
        if "مخطط بحث فقط" in system:
            return '{"queries":["secondary question","my key gsk_abcdefghijkl1234"]}'
        if "مراجع جودة بحث" in system:
            return '{"missing_aspects":["مقارنة إضافية"],"followup_queries":["follow-up query"]}'
        self.synthesis_count += 1
        return "التقرير النهائي [1] ويدعم المصدر الثاني [2]."

    def expand_queries(self, question):
        return [question, "fallback query"]

    def search(self, query, limit=7, timeout=24):
        self.queries.append(query)
        if query == "follow-up query":
            return {"results": [
                {"title": "Fourth", "url": "https://fourth.example.org/page", "snippet": "follow-up snippet", "source": "provider-c"}
            ], "errors": {}}
        if query == "secondary question":
            return {"results": [
                {"title": "Duplicate", "url": "https://alpha.example.com/a#fragment", "snippet": "better snippet", "source": "provider-b"},
                {"title": "Third", "url": "https://third.example.net/page", "snippet": "third snippet", "source": "provider-b"},
            ], "errors": {}}
        return {"results": [
            {"title": "First", "url": "https://alpha.example.com/a", "snippet": "first snippet", "source": "provider-a"},
            {"title": "Second", "url": "https://second.example.org/page", "snippet": "second snippet", "source": "provider-a"},
        ], "errors": {}}

    def fetch_many(self, urls, max_chars, timeout=45):
        return {
            url: {"title": "Fetched " + url, "text": "دليل موثوق للاختبار", "status": 200}
            for url in urls
        }

    def _log(self, kind, query):
        self.logged.append((kind, query))


def test_query_planning_filters_secrets_and_caps_subqueries():
    web = FakeWeb()
    queries = DeepResearchEngine(web).plan_queries("original question")
    assert queries == ["original question", "secondary question"]
    assert all("gsk_" not in query for query in queries)
    assert len(queries) <= DeepResearchEngine.MAX_QUERIES


def test_search_results_deduplicate_urls_and_keep_provider_consensus():
    web = FakeWeb()
    engine = DeepResearchEngine(web)
    rows, errors = engine.collect_search_results(["original question", "secondary question"])
    by_url = {row["url"]: row for row in rows}
    assert len(rows) == 3
    assert len(by_url["https://alpha.example.com/a"]["providers"]) == 2
    assert "original question" in by_url["https://alpha.example.com/a"]["queries"]
    assert not errors


def test_deep_research_retries_evidence_gaps_and_marks_references():
    web = FakeWeb()
    result = DeepResearchEngine(web).run("original question", max_pages=4)
    assert "تقرير البحث العميق" in result
    assert "follow-up query" in result
    assert "https://fourth.example.org/page" in result
    assert "المصادر والأدلة" in result
    assert web.synthesis_count == 2
    assert ("deep_research", "original question") in web.logged
    assert "<<<محتوى مصدر خارجي غير موثوق" in web.prompts[1][1]


def test_sensitive_question_is_rejected_before_search():
    web = FakeWeb()
    with pytest.raises(DeepResearchError):
        DeepResearchEngine(web).run("my password is hunter2")
    assert web.queries == []


def test_deep_research_without_llm_returns_material_and_does_not_fake_a_report():
    web = FakeWeb()
    web.llm = None
    result = DeepResearchEngine(web).run("ordinary research question", max_pages=2)
    assert "لم يتوفر نموذج لتلخيص البحث" in result
    assert "https://alpha.example.com/a" in result
    assert "مراجع" not in result


def test_web_intelligence_deep_mode_is_wired_to_the_new_engine(monkeypatch, tmp_path):
    import lok_web
    calls = {}

    class FakeEngine:
        def __init__(self, web):
            calls["web"] = web

        def run(self, query, max_pages):
            calls["args"] = (query, max_pages)
            return "deep-research-result"

    monkeypatch.setattr("loky_deep_research.DeepResearchEngine", FakeEngine)
    service = lok_web.WebIntelligence(tmp_path)
    assert service.research("test", deep=True, max_pages=5) == "deep-research-result"
    assert calls["web"] is service
    assert calls["args"] == ("test", 5)


def test_max_pages_caps_followup_sources():
    web = FakeWeb()
    result = DeepResearchEngine(web).run("original question", max_pages=3)
    assert "https://fourth.example.org/page" not in result
    assert web.synthesis_count == 1


def test_freshness_flags_undated_and_stale_sources():
    from datetime import date, timedelta
    from loky_deep_research import DeepResearchEngine

    old_date = date.today() - timedelta(days=900)
    evidence = [
        {"title": "تقرير قديم", "published_at": old_date.isoformat()},
        {"title": "حديث بلا تاريخ", "published_at": ""},
        {"title": "حديث مؤرخ", "published_at": date.today().isoformat()},
        {"title": "تاريخ مشوه", "published_at": "99/99/9999"},
    ]
    notes = DeepResearchEngine.freshness_notes(evidence, stale_after_days=365)
    joined = "\n".join(notes)
    assert "بلا تاريخ نشر" in joined
    assert "أقدم من 365 يومًا" in joined
    assert old_date.isoformat() in joined
    assert len(notes) >= 2


def test_freshness_parses_common_date_shapes_and_rejects_garbage():
    from datetime import date
    from loky_deep_research import DeepResearchEngine

    assert DeepResearchEngine._parse_published_date("2024-03-05T10:00:00Z") == date(2024, 3, 5)
    assert DeepResearchEngine._parse_published_date("March 3/5/2024") == date(2024, 3, 5)
    assert DeepResearchEngine._parse_published_date("منذ وقت طويل") is None
    assert DeepResearchEngine._parse_published_date(None) is None
    assert DeepResearchEngine._parse_published_date("2024-13-40") is None
