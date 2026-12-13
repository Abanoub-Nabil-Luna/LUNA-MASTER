# -*- coding: utf-8 -*-
"""اختبارات مزامنة الدراسة — المرحلة 1 (قسم 10.10: تبادل ملف بين أجهزة المستخدم).

كل شيء على كود التطبيق الحقيقي عبر StudySuite وموجّه الأوامر (study_harness)
— نموذج للاختبارات فقط، والمحرك والمخزن حقيقيان.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

import study_harness as h  # noqa: E402
from loky_study_suite import StudySuite  # noqa: E402
from study_sync import SyncError, import_sync  # noqa: E402

PHYSICS = ("قانون نيوتن الثاني: القوة تساوي الكتلة في التسارع ووحدتها النيوتن. "
           "الكتلة مقدار مادة الجسم وتقاس بالكيلوجرام. التسارع معدل تغير السرعة بالنسبة للزمن. "
           "الاحتكاك قوة تعاكس حركة الأجسام المتماسكة. وزن الجسم قوة جذب الأرض له. " * 2)


def _device_a(tmp_path):
    suite = StudySuite(tmp_path / "a", llm=None)
    src = suite.import_source("فيزياء", PHYSICS, subject="فيزياء")
    suite.generate_flashcards(src["id"], count=4)
    exam = (datetime.now().date() + timedelta(days=10)).isoformat()
    suite.create_study_plan("فيزياء", ["القوة", "الكتلة"], exam, minutes_per_day=45)
    return suite, src


def _shift_review(card: dict, *, days: int) -> dict:
    review = (datetime.now().astimezone() + timedelta(days=days)).isoformat(timespec="seconds")
    return dict(card, last_reviewed_at=review, reviews=int(card.get("reviews", 0)) + 1)


# ---------------------------------------------------------------- التصدير
def test_export_creates_marked_payload_with_all_entities(tmp_path):
    suite, _ = _device_a(tmp_path)
    suite.record_study_session("فيزياء", 30)
    out = suite.export_sync_file(tmp_path / "sync.json", device="لابتوب")
    payload = json.loads((tmp_path / "sync.json").read_text(encoding="utf-8"))
    assert payload["sync"] == "veio_study_sync" and payload["version"] == 1
    assert payload["device"] == "لابتوب"
    assert payload["counts"]["flashcards"] == 4 and payload["counts"]["plans"] == 1
    assert payload["counts"]["sessions"] == 1 and payload["counts"]["notes"] == 0
    assert out["counts"]["flashcards"] == 4


# ---------------------------------------------------------------- الدمج الأولي والثنائي
def test_initial_import_then_bidirectional_merge_ends_identical(tmp_path):
    suite_a, _ = _device_a(tmp_path)
    path = tmp_path / "sync_a.json"
    suite_a.export_sync_file(path, device="لابتوب")

    suite_b = StudySuite(tmp_path / "b", llm=None)
    report = suite_b.import_sync_file(path)
    assert report["applied"] and report["entities"]["flashcards"]["stats"]["added"] == 4
    assert len(suite_b.list_flashcards()) == 4

    suite_a.review_flashcard(suite_a.list_flashcards()[0]["id"], 4)
    suite_b.review_flashcard(suite_b.list_flashcards()[1]["id"], 4)
    suite_b.record_study_session("فيزياء", 25, "من التابلت")
    path_b = tmp_path / "sync_b.json"
    suite_b.export_sync_file(path_b, device="تابلت")
    suite_a.import_sync_file(path_b)

    back = tmp_path / "sync_a2.json"
    suite_a.export_sync_file(back)
    suite_b.import_sync_file(back)

    for entity in ("flashcards", "plans", "notes", "sessions"):
        a_rows = sorted(json.dumps(r, sort_keys=True, ensure_ascii=False) for r in suite_a._rows(entity))
        b_rows = sorted(json.dumps(r, sort_keys=True, ensure_ascii=False) for r in suite_b._rows(entity))
        assert a_rows == b_rows, f"الجهازان لم يتطابقا في {entity}"
    assert len(suite_a.list_flashcards()) == 4, "لا ازدواج ولا فقد"


def test_merge_flashcards_newer_review_wins_and_no_data_loss(tmp_path):
    suite, _ = _device_a(tmp_path)
    cards = suite.list_flashcards()
    remote_cards = [dict(c) for c in cards]
    remote_cards[0] = _shift_review(remote_cards[0], days=1)
    local_cards = [dict(c) for c in cards]
    local_cards[1] = _shift_review(local_cards[1], days=1)
    remote_cards[2] = dict(remote_cards[2], last_reviewed_at=None)
    local_cards[2] = dict(local_cards[2], last_reviewed_at=None, question=local_cards[2]["question"] + "؟")
    from study_sync import merge_flashcards
    merged, stats = merge_flashcards(local_cards, remote_cards)
    by_id = {c["id"]: c for c in merged}
    assert stats["took_remote"] == 1 and stats["kept_local"] == 2
    assert by_id[cards[0]["id"]]["reviews"] == cards[0]["reviews"] + 1, "من راجع آخرًا يفوز"
    assert by_id[cards[1]["id"]]["reviews"] == cards[1]["reviews"] + 1, "المحلي الأحدث يبقى"
    assert by_id[cards[2]["id"]]["question"] == local_cards[2]["question"], "تعارض بلا مرجع زمني يبقى للمحلي"


def test_merge_plans_done_is_monotonic_and_extra_items_added(tmp_path):
    suite, _ = _device_a(tmp_path)
    plan_local = suite.list_plans()[0]
    plan_local["schedule"][0]["done"] = True
    suite._save_rows("plans", [plan_local])
    remote = json.loads(json.dumps(plan_local, ensure_ascii=False))
    remote["schedule"][1]["done"] = True
    remote["schedule"].append({"date": remote["schedule"][0]["date"], "topic": "مراجعة إضافية",
                               "duration_minutes": 30, "kind": "مراجعة", "done": True})
    from study_sync import merge_plans
    merged, stats = merge_plans([plan_local], [remote])
    assert stats["merged"] == 1
    schedule = merged[0]["schedule"]
    assert schedule[0]["done"] and schedule[1]["done"], "الإنجاز تراكمي من الجهازين"
    assert any(x["topic"] == "مراجعة إضافية" for x in schedule), "البنود الزائدة تُضاف"


def test_import_backup_created_before_merge(tmp_path):
    suite, _ = _device_a(tmp_path)
    path = tmp_path / "sync.json"
    suite.export_sync_file(path)
    extra = StudySuite(tmp_path / "other", llm=None)
    src = extra.import_source("فيزياء", PHYSICS, subject="فيزياء")
    extra.generate_flashcards(src["id"], count=2)
    extra.export_sync_file(tmp_path / "sync2.json")
    suite.import_sync_file(tmp_path / "sync2.json")
    backups = list((suite.root / "backups").glob("flashcards.*_sync.json"))
    assert backups, "نسخة احتياطية فورية قبل الدمج"


def test_preview_applies_nothing(tmp_path):
    suite, _ = _device_a(tmp_path)
    path = tmp_path / "sync.json"
    suite.export_sync_file(path)
    fresh = StudySuite(tmp_path / "fresh", llm=None)
    plan = fresh.preview_sync_file(path)
    assert plan["applied"] is False and plan["entities"]["flashcards"]["added"] == 4
    assert fresh.list_flashcards() == [] and fresh.list_plans() == []


# ---------------------------------------------------------------- رفض صادق
def test_import_refuses_missing_corrupt_foreign_and_newer_version(tmp_path):
    suite = StudySuite(tmp_path / "s", llm=None)
    with pytest.raises(SyncError, match="غير موجود"):
        suite.import_sync_file(tmp_path / "missing.json")
    corrupt = tmp_path / "corrupt.json"
    corrupt.write_text("{not json", encoding="utf-8")
    with pytest.raises(SyncError, match="تالف"):
        suite.import_sync_file(corrupt)
    pack = tmp_path / "pack.json"
    pack.write_text(json.dumps({"pack": "veio_content_pack", "version": 1}), encoding="utf-8")
    with pytest.raises(SyncError, match="مش ملف مزامنة"):
        suite.import_sync_file(pack)
    newer = tmp_path / "newer.json"
    newer.write_text(json.dumps({"sync": "veio_study_sync", "version": 99, "entities": {}}), encoding="utf-8")
    with pytest.raises(SyncError, match="أحدث من نسختك"):
        suite.import_sync_file(newer)


# ---------------------------------------------------------------- المسار الحقيقي
def test_sync_roundtrip_via_router(tmp_path):
    ns, log = h.load(tmp_path, llm=None)

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    suite = ns["STUDY_SUITE"]
    _device_a_ns(suite)
    assert run("صدّر ملف مزامنة")
    assert log["launched"][-1][0] == "sync_export" and not log["errors"]
    text = str(log["results"][-1][1])
    assert "ملف مزامنة" in text and "بيانات دراستك الشخصية" in text
    sync_file = sorted(Path(tmp_path).rglob("sync_*.json"))
    assert sync_file, "ملف المزامنة كُتب فعليًا"

    assert run("استورد ملف مزامنة")
    assert log["errors"], "بلا مرفق يرفض بصدق ويصل للمستخدم"
    assert "أرفق ملف المزامنة" in str(log["errors"][-1][1])

    ns['attachments_ref']()[:] = [{'path': str(sync_file[0]), 'name': sync_file[0].name,
                                   'content': '', 'kind': 'text'}]
    fresh_check = ns["STUDY_SUITE"]
    assert run("استورد ملف مزامنة")
    assert log["launched"][-1][0] == "sync_import" and not log["errors"]
    text = str(log["results"][-1][1])
    assert "استيراد مزامنة" in text
    assert "متطابق 4" in text, "إعادة استيراد تصدير نفس الجهاز = تعرف لا ازدواج"
    assert len(fresh_check.list_flashcards()) == 4


def _device_a_ns(suite):
    src = suite.import_source("فيزياء", PHYSICS, subject="فيزياء")
    suite.generate_flashcards(src["id"], count=4)
    exam = (datetime.now().date() + timedelta(days=10)).isoformat()
    suite.create_study_plan("فيزياء", ["القوة", "الكتلة"], exam, minutes_per_day=45)
