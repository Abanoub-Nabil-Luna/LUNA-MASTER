"""Offline tests for VEIO-native deep research (no live network)."""
from datetime import date
from pathlib import Path
import re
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
        self.review_calls = 0

    def _ask(self, system, user, max_tokens):
        self.prompts.append((system, user, max_tokens))
        if "مخطط بحث فقط" in system:
            return '{"queries":["secondary question","my key gsk_abcdefghijkl1234"]}'
        if "مراجع جودة بحث" in system:
            self.review_calls += 1
            return '{"missing_aspects":["مقارنة إضافية"],"followup_queries":["follow-up query"]}'
        if "مدقق تعارض" in system:
            return ('{"conflicts":[{"topic":"اختلاف في الرقم","sources":[1,2],'
                    '"note":"مصدران يذكران رقماً مختلفاً"}]}')
        if "مدقق ادعاءات" in system:
            return ('{"claims":[{"text":"ادعاء مسند للمصدر","kind":"fact","sources":[1]},'
                    '{"text":"ربما يتغير الأمر لاحقاً","kind":"inference","sources":[]}]}')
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


def test_followup_round_has_bounded_budget_independent_of_page_cap():
    web = FakeWeb()
    result = DeepResearchEngine(web).run("original question", max_pages=3)
    # جولة سد النقص لها ميزانية مستقلة — لا تُلغى لأن الجولة الأولى استهلكت الحد.
    assert "https://fourth.example.org/page" in result
    assert web.synthesis_count == 2
    total_sources = len(re.findall(r"^\[\d+\] ", result, flags=re.M))
    assert total_sources <= 3 + DeepResearchEngine.FOLLOWUP_PAGES_PER_ROUND


def test_gap_rounds_are_bounded_and_each_round_has_its_own_budget():
    class MultiGapWeb(FakeWeb):
        def _ask(self, system, user, max_tokens):
            if "مراجع جودة بحث" in system:
                self.review_calls += 1
                if self.review_calls == 1:
                    return '{"followup_queries":["follow-up query"]}'
                return '{"followup_queries":["second follow-up"]}'
            return super()._ask(system, user, max_tokens)

        def search(self, query, limit=7, timeout=24):
            if query == "second follow-up":
                return {"results": [
                    {"title": "Fifth", "url": "https://fifth.example.org/page",
                     "snippet": "second follow-up snippet", "source": "provider-d"}
                ], "errors": {}}
            return super().search(query, limit=limit, timeout=timeout)

    web = MultiGapWeb()
    result = DeepResearchEngine(web).run("original question", max_pages=4)
    assert web.synthesis_count == 3  # الجولة الأولى + جولتا سد نقص محكومتان
    assert "https://fourth.example.org/page" in result
    assert "https://fifth.example.org/page" in result
    assert web.review_calls == DeepResearchEngine.MAX_GAP_ROUNDS


def test_conflict_detection_is_reported_with_source_numbers():
    web = FakeWeb()
    result = DeepResearchEngine(web).run("original question", max_pages=4)
    assert "## التعارضات بين المصادر" in result
    assert "اختلاف في الرقم" in result
    assert "[1] و[2]" in result


def test_claim_classification_is_rendered_with_kinds():
    web = FakeWeb()
    result = DeepResearchEngine(web).run("original question", max_pages=4)
    assert "## توصيف الادعاءات" in result
    assert "[حقيقة مسندة] [1]" in result
    assert "[استنتاج]" in result


def test_claim_classification_heuristic_fallback_without_model():
    draft = (
        "خلاصة\n"
        "السعر الحالي للمعدن ارتفع وفق المصدر الأول [1] وفقًا للبيانات.\n"
        "ربما يستمر الارتفاع خلال الأشهر القادمة حسب الاتجاه.\n"
        "السعر سيصل إلى مئة دولار بالضبط في يناير.\n"
        "- نقطة قائمة قصيرة\n"
    )
    claims = DeepResearchEngine._classify_claims_heuristic(draft, source_count=2)
    kinds = {claim["kind"] for claim in claims}
    assert kinds == {"fact", "inference", "unverified"}
    fact = next(c for c in claims if c["kind"] == "fact")
    assert fact["sources"] == [1]


def test_recency_flags_stale_sources_and_missing_dates_for_time_sensitive_question():
    class DatedWeb(FakeWeb):
        def fetch_many(self, urls, max_chars, timeout=45):
            pages = {}
            for url in urls:
                published = "2020-01-15" if "second.example.org" in url else ""
                pages[url] = {"title": "Fetched " + url, "text": "دليل موثوق للاختبار",
                              "status": 200, "published_at": published}
            return pages

    web = DatedWeb()
    result = DeepResearchEngine(web).run("ما هو سعر الذهب اليوم؟", max_pages=4)
    assert "## حداثة المصادر" in result
    assert "تجاوز حد الحداثة" in result
    assert "2020-01-15" in result
    assert "لم تُعامل على أنها حديثة" in result


def test_check_recency_parses_dates_and_honors_only_extracted_data():
    engine = DeepResearchEngine(FakeWeb())
    assert DeepResearchEngine._parse_published("2024-06-01T10:00:00") == date(2024, 6, 1)
    assert DeepResearchEngine._parse_published("2023/02/03") == date(2023, 2, 3)
    assert DeepResearchEngine._parse_published("2020") is None  # سنة بلا يوم: غير متاح
    assert DeepResearchEngine._parse_published("بدون تاريخ") is None
    report = engine.check_recency("آخر أخبار السوق", [
        {"published_at": "2020-01-01"},
        {"published_at": ""},
    ])
    assert report["recency_sensitive"] is True
    assert report["stale"][0]["source"] == 1
    assert report["missing_dates"] == [2]
    plain = engine.check_recency("ما تعريف التمثيل الضوئي؟", [{"published_at": ""}])
    assert plain["recency_sensitive"] is False


def test_evidence_index_verifies_every_citation():
    engine = DeepResearchEngine(FakeWeb())
    evidence = [
        {"title": "أول", "url": "https://a.example/1", "domain": "a.example",
         "published_at": "2024-05-01", "fetched": True, "providers": ["p1"]},
        {"title": "ثاني", "url": "https://b.example/2", "domain": "b.example",
         "published_at": "", "fetched": False, "providers": []},
    ]
    index = engine.build_evidence_index("ادعاء [1] وادعاء آخر [2].", evidence)
    assert index["citations_checked"] == 2 and index["valid"] is True
    assert index["entries"][0]["url"] == "https://a.example/1"
    assert index["entries"][0]["published_at"] == "2024-05-01"
    assert index["entries"][1]["fetched"] is False
    assert index["unused_sources"] == []

    bad = engine.build_evidence_index("إحالة [1] وإحالة وهمية [9].", evidence)
    assert bad["valid"] is False and bad["out_of_range"] == [9]
    assert len(bad["unused_sources"]) == 1 and bad["unused_sources"][0]["citation"] == 2

    empty = engine.build_evidence_index("لا إحالات هنا.", evidence)
    assert empty["citations_checked"] == 0 and len(empty["unused_sources"]) == 2


def test_report_includes_evidence_index_section():
    web = FakeWeb()
    result = DeepResearchEngine(web).run("ما تعريف التمثيل الضوئي؟", max_pages=4)
    assert "## فهرس الأدلة والإحالات" in result
    assert "تم التحقق من" in result
