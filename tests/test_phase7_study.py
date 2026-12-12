"""Phase 7 batch 1 — page-aware citations, daily study digest, daily-challenge fallback."""
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "study"))

from loky_study_suite import StudySuite, StudySuiteError

MAIN_SRC = (ROOT / "main.py").read_text(encoding="utf-8")
# دفعة 24: وحدات الواجهة المستخرجة؛ مصدرها الحرفي يُلحق هنا حتى تبقى اختبارات العقد على نفس النص.
for _extracted_ui in ("study_menu", "feature_centers", "integrations_center", "semantic_memory_page"):
    MAIN_SRC = MAIN_SRC + "\n" + (ROOT / "modules" / "ui" / (_extracted_ui + ".py")).read_text(encoding="utf-8")

PAGE7_TEXT = "[صفحة 7]\nالصخور الرسوبية تتكون من رواسب متراكمة على مدى ملايين السنين."


def make_suite(base):
    suite = StudySuite(base)
    source = suite.import_source("rock_notes.pdf", PAGE7_TEXT)
    return suite, source


def test_chunks_track_page_numbers():
    text = ("[صفحة 1]\n" + "كلمة افتتاحية " * 200 + "\n\n[صفحة 3]\n" + "الصخور الرسوبية " * 200)
    chunks = StudySuite._chunks({"id": "s1", "name": "rock.pdf", "text": text})
    assert chunks, "expected at least one chunk"
    assert all("page" in c for c in chunks)
    pages = [c["page"] for c in chunks]
    assert 1 in pages and 3 in pages
    first_paged = next(c for c in chunks if c["page"] == 3)
    assert "الصخور الرسوبية" in first_paged["text"]


def test_chunks_without_pages_yield_none():
    chunks = StudySuite._chunks({"id": "s1", "name": "notes.md",
                                 "text": "نص عادي بدون علامات\n\nفقرة ثانية طويلة بما يكفي للفحص"})
    assert chunks and all(c["page"] is None for c in chunks)


def test_citation_includes_page_when_known():
    hit = {"source_name": "كتاب.pdf", "chunk": "2", "page": 5}
    assert StudySuite._citation(hit).endswith("، صفحة 5")
    hit_no_page = {"source_name": "كتاب.pdf", "chunk": "2", "page": None}
    assert "صفحة" not in StudySuite._citation(hit_no_page)


def test_ask_sources_offline_cites_page(tmp_path):
    suite, _ = make_suite(tmp_path)
    answer = suite.ask_sources("ايه هي الصخور الرسوبية؟")
    assert "صفحة 7" in answer


def test_daily_digest_counts_today_activity(tmp_path):
    suite, _ = make_suite(tmp_path)
    now = datetime.now().astimezone()
    suite.record_study_session("جيولوجيا", 40)
    suite.record_study_session("رياضيات", 20)
    yesterday = (now - timedelta(days=1)).isoformat(timespec="seconds")
    suite._save_rows("sessions", suite._rows("sessions") + [
        {"id": "old1", "subject": "قديم", "minutes": 90, "note": "", "created_at": yesterday}])
    digest = suite.daily_digest()
    assert digest["study_minutes"] == 60
    assert digest["study_sessions"] == 2
    assert digest["date"] == now.date().isoformat()
    assert isinstance(digest["streak"], dict)


def test_daily_digest_text_renders_evidence(tmp_path):
    suite, _ = make_suite(tmp_path)
    suite.record_study_session("جيولوجيا", 25)
    text = suite.daily_digest_text()
    assert "حصاد اليوم" in text
    assert "25 دقيقة" in text


def test_daily_digest_text_empty_state(tmp_path):
    suite, _ = make_suite(tmp_path)
    text = suite.daily_digest_text()
    assert "مفيش نشاط دراسي" in text


def test_main_registers_digest_and_challenge_fallback_commands():
    assert re.search(r"حصاد\\s\+اليوم", MAIN_SRC)
    assert "daily_digest_text()" in MAIN_SRC
    assert "weak_topics(limit=1)" in MAIN_SRC
    assert "list_sources()" in MAIN_SRC
    assert "حصاد اليوم" in MAIN_SRC


def seed_cards(suite, source_id, source_name="rock.pdf"):
    cards = suite._rows("flashcards")
    data = (("ايه هي الصخور الرسوبية", "رواسب متراكمة"),
            ("امتى تتكون", "ملايين السنين"),
            ("ايه الرواسب", "رواسب"),
            ("مين اكتشفها", "جيولوجيون"))
    for q, a in data:
        cards.append({"id": f"c{len(cards) + 1}", "source_id": source_id, "source_name": source_name,
                      "question": q, "answer": a, "repetitions": 0, "interval_days": 0, "ease": 2.5,
                      "due_at": "2020-01-01T00:00:00+00:00", "last_reviewed_at": None, "reviews": 0,
                      "created_at": "2020-01-01T00:00:00+00:00"})
    suite._save_rows("flashcards", cards)


def test_placement_quiz_needs_cards(tmp_path):
    suite, _ = make_suite(tmp_path)
    try:
        suite.placement_quiz()
        raise AssertionError("expected StudySuiteError")
    except StudySuiteError as exc:
        assert "3 بطاقات" in str(exc)


def test_placement_quiz_picks_due_first(tmp_path):
    suite, source = make_suite(tmp_path)
    seed_cards(suite, source["id"])
    placement = suite.placement_quiz(count=3)
    assert placement["status"] == "pending"
    assert len(placement["items"]) == 3
    assert placement["result"] is None
    text = suite.placement_text(placement)
    assert "تقييم المستوى" in text and "إجابات التقييم" in text


def test_grade_placement_scores_and_levels(tmp_path):
    suite, source = make_suite(tmp_path)
    seed_cards(suite, source["id"])
    suite.placement_quiz(count=4)
    graded = suite.grade_placement(["رواسب متراكمة", "", "رواسب", "لا اعرف"])
    result = graded["result"]
    assert result["score"] == 2 and result["total"] == 4
    assert result["percent"] == 50.0 and result["level"] == "متوسط"
    assert result["per_source"][0]["source_name"] == "rock.pdf"
    assert "rock.pdf" in result["review_suggestions"]
    assert suite.placement_result_text(graded).startswith("🎯")
    try:
        suite.grade_placement(["x"])
        raise AssertionError("expected StudySuiteError")
    except StudySuiteError:
        pass


def test_grade_placement_excellent_level(tmp_path):
    suite, source = make_suite(tmp_path)
    seed_cards(suite, source["id"])
    suite.placement_quiz(count=4)
    graded = suite.grade_placement(["رواسب متراكمة", "ملايين السنين", "رواسب", "جيولوجيون"])
    assert graded["result"]["level"] == "ممتاز"
    assert graded["status"] == "graded"
    assert graded["graded_at"]


def test_main_registers_placement_commands():
    assert re.search(r"تقييم\\s\+المستوى", MAIN_SRC)
    assert "placement_quiz()" in MAIN_SRC
    assert "grade_placement(answers)" in MAIN_SRC
    assert "placement_result_text" in MAIN_SRC
    assert "تقييم المستوى" in MAIN_SRC


def test_study_menu_and_center_list_new_tools():
    assert "('تقييم المستوى', 'تقييم المستوى')" in MAIN_SRC
    assert "('حصاد اليوم الدراسي', 'حصاد اليوم')" in MAIN_SRC
    assert "('تحدي اليوم', 'تحدي اليوم')" in MAIN_SRC
    assert "('إجابات التحدي', 'إجابات التحدي')" in MAIN_SRC
    assert "إجابات التقييم: أ1؛ أ2; ..." in MAIN_SRC
    assert "حصاد اليوم` — نشاط دراستك النهاردة بالأرقام" in MAIN_SRC
