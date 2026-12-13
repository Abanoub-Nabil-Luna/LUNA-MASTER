# -*- coding: utf-8 -*-
"""اختبارات استيراد بطاقات Anki (TSV) — إكمال زوج التصدير/الاستيراد (قسم 10.6).

كل شيء على كود التطبيق الحقيقي عبر StudySuite وموجّه الأوامر (study_harness)
— نموذج للاختبارات فقط، والمحرك والمخزن حقيقيان.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

import study_harness as h  # noqa: E402
from loky_study_suite import StudySuite  # noqa: E402

ANKI_FILE = (
    "#separator:tab\n"
    "#html:false\n"
    "#tags column:3\n"
    "ما تعريف القوة؟\tمعدل تغير الزخم أو ما يجعل الجسم يتسارع\tفيزياء نيوتن\n"
    "\n"
    "# هذا سطر تعليق يتخطى\n"
    "ما وحدة القوة؟\tالنيوتن\tفيزياء\n"
    "سطر بعمود واحد فقط\t\t\n"
)

ANKI_HTML = (
    "#separator:tab\n"
    "#html:true\n"
    "ما هي <b>الطاقة الحركية</b>؟\tنصف الكتلة في مربع السرعة<br>أي E = ½mv²\n"
)


def test_anki_import_parses_headers_tags_and_skips_comments(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    path = tmp_path / "anki_deck.txt"
    path.write_text(ANKI_FILE, encoding="utf-8")
    stats = suite.import_anki_tsv(path)
    assert stats["imported"] == 2 and stats["skipped"] >= 1, "سطر العمود الواحد يتخطى بصدق"
    cards = [c for c in suite.list_flashcards() if c.get("kind") == "anki"]
    assert len(cards) == 2
    by_q = {c["question"]: c for c in cards}
    assert "ما تعريف القوة؟" in by_q and "ما وحدة القوة؟" in by_q
    assert by_q["ما تعريف القوة؟"]["subject"] == "فيزياء", "المادة من أول وسم"
    assert by_q["ما تعريف القوة؟"]["due_at"], "البطاقة مستحقة للمراجعة الآن"
    assert by_q["ما تعريف القوة؟"]["scheduler"] == "fsrs", "الجدولة تبقى FSRS المحلية"
    assert by_q["ما تعريف القوة؟"]["fsrs"], "حالة FSRS أولية موجودة"


def test_anki_import_dedupes_against_existing_and_internally(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    path = tmp_path / "deck.txt"
    path.write_text(ANKI_FILE, encoding="utf-8")
    first = suite.import_anki_tsv(path)
    assert first["imported"] == 2
    again = suite.import_anki_tsv(path)
    assert again["imported"] == 0 and again["duplicates"] == 2
    assert len([c for c in suite.list_flashcards() if c.get("kind") == "anki"]) == 2


def test_anki_import_html_true_sanitizes_tags_keeps_line_breaks(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    path = tmp_path / "html.txt"
    path.write_text(ANKI_HTML, encoding="utf-8")
    stats = suite.import_anki_tsv(path)
    card = next(c for c in suite.list_flashcards() if c.get("kind") == "anki")
    assert stats["imported"] == 1
    assert "<b>" not in card["question"], "مكتبة البطاقات نص عادي — الوسوم تُنقّح دائمًا"
    assert "الطاقة الحركية" in card["question"]
    assert "\n" in card["answer"], "فاصل الأسطر <br> يتحول لسطر حقيقي"


def test_anki_import_subject_parameter_overrides_tags(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    path = tmp_path / "deck.txt"
    path.write_text(ANKI_FILE, encoding="utf-8")
    stats = suite.import_anki_tsv(path, subject="علوم عامة")
    assert stats["subject"] == "علوم عامة"
    assert all(c["subject"] == "علوم عامة"
               for c in suite.list_flashcards() if c.get("kind") == "anki")


def test_anki_import_refuses_missing_empty_and_invalid_files(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    with pytest.raises(Exception, match="غير موجود"):
        suite.import_anki_tsv(tmp_path / "missing.txt")
    empty = tmp_path / "empty.txt"
    empty.write_text("#separator:tab\n", encoding="utf-8")
    with pytest.raises(Exception, match="مفيهوش بطاقات"):
        suite.import_anki_tsv(empty)
    dupes = tmp_path / "dupes.txt"
    dupes.write_text(ANKI_FILE, encoding="utf-8")
    suite.import_anki_tsv(dupes)
    result = suite.import_anki_tsv(dupes)
    assert result["imported"] == 0 and result["duplicates"] == 2, "كل المكرر لا يُستورد ولا يُرفض بالكامل"


def test_anki_import_via_real_router_with_attachment(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    suite = ns["STUDY_SUITE"]
    path = tmp_path / "my_deck.tsv"
    path.write_text(ANKI_FILE, encoding="utf-8")
    ns['attachments_ref']()[:] = [{'path': str(path), 'name': 'my_deck.tsv',
                                   'content': '', 'kind': 'text'}]

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("استورد بطاقات Anki")
    assert log["launched"][-1][0] == "anki_import" and not log["errors"]
    text = str(log["results"][-1][1])
    assert "استيراد بطاقات Anki" in text and "2 بطاقة" in text
    assert "FSRS" in text
    assert len([c for c in suite.list_flashcards() if c.get("kind") == "anki"]) == 2


def test_anki_import_via_router_without_attachment_refuses_honestly(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    ns['attachments_ref']()[:] = []

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("استورد بطاقات Anki")
    assert log["launched"][-1][0] == "anki_import"
    assert log["errors"], "بلا مرفق يرفض بصدق في رسالة المستخدم"
    assert "غير موجود" in str(log["errors"][-1][1])
