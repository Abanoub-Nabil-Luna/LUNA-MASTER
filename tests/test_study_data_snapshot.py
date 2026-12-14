# -*- coding: utf-8 -*-
"""اختبارات اللقطة الموحدة (المواصفة قسم 12: فحص قابلية SQLite — بقياس واختبار استعادة).

إثبات قابلية مقيس: تصدير كل ملفات الدراسة JSON في قاعدة SQLite واحدة واستعادتها
بالتحقق من بصمات sha256 — بلا ترحيل للبيانات الحية. كل شيء عبر StudySuite
وموجّه الأوامر الحقيقيين — بلا Mock.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

import study_harness as h  # noqa: E402
from loky_study_suite import StudySuite, StudySuiteError  # noqa: E402
from study_data_snapshot import SnapshotError  # noqa: E402

PHYSICS = ("قانون نيوتن الأول: الجسم يبقى في حالة سكون أو حركة منتظمة إلا إذا "
           "أثرت عليه قوة محصلة. قانون نيوتن الثاني: F = m × a. " * 2)


def _suite_with_data(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    src = suite.import_source("فيزياء", PHYSICS, subject="فيزياء")
    suite.generate_quiz(src["id"], count=4)
    suite.generate_flashcards(src["id"], count=4)
    return suite


def test_snapshot_round_trip_restores_identical_rows(tmp_path):
    suite = _suite_with_data(tmp_path)
    expected = {name: suite._rows(name) for name in suite.paths}
    summary = suite.create_unified_snapshot()
    assert summary["files"] == len(suite.paths) and summary["rows"] > 0
    assert Path(summary["path"]).is_file() and summary["size_bytes"] > 0
    assert suite.verify_unified_snapshot(summary["path"])["ok"] is True

    mutate = suite._rows("flashcards")
    mutate[0]["question"] = "سؤال بعد التخريب"
    suite._save_rows("flashcards", mutate)
    assert suite._rows("flashcards")[0]["question"] != expected["flashcards"][0]["question"]

    out = suite.restore_unified_snapshot(summary["path"])
    assert out["restored_files"] == len(suite.paths)
    for name, rows in expected.items():
        assert suite._rows(name) == rows, f"الاستعادة مطابقة صفًا بصف: {name}"


def test_snapshot_refuses_corrupt_json_upfront(tmp_path):
    suite = _suite_with_data(tmp_path)
    corrupt = suite.paths["learner_profile"]
    corrupt.write_text("{not json", encoding="utf-8")
    with pytest.raises(SnapshotError) as exc:
        suite.create_unified_snapshot(tmp_path / "snap.sqlite")
    assert "learner_profile" in str(exc.value) and "تالف" in str(exc.value)
    assert not (tmp_path / "snap.sqlite").exists(), "لا قاعدة ناقصة أبدًا"


def test_restore_refuses_tampered_snapshot_without_touching_live_files(tmp_path):
    suite = _suite_with_data(tmp_path)
    summary = suite.create_unified_snapshot()
    before = {name: suite._rows(name) for name in suite.paths}

    import sqlite3
    conn = sqlite3.connect(summary["path"])
    conn.execute("UPDATE data SET payload = '{\"tampered\": true}' WHERE rowid = 1")
    conn.commit()
    conn.close()

    with pytest.raises(SnapshotError) as exc:
        suite.restore_unified_snapshot(summary["path"])
    assert "لا تطابق" in str(exc.value) or "تالفة" in str(exc.value)
    for name, rows in before.items():
        assert suite._rows(name) == rows, "الرفض يترك البيانات الحية كما هي"


def test_restore_refuses_missing_snapshot_and_unknown_file(tmp_path):
    suite = _suite_with_data(tmp_path)
    with pytest.raises(SnapshotError):
        suite.restore_unified_snapshot(tmp_path / "غير-موجود.sqlite")
    import sqlite3
    summary = suite.create_unified_snapshot()
    conn = sqlite3.connect(summary["path"])
    conn.execute("DELETE FROM meta WHERE key = 'sha256:flashcards'")
    conn.commit()
    conn.close()
    with pytest.raises(SnapshotError):
        suite.restore_unified_snapshot(summary["path"])


def test_router_round_trip(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    suite = ns["STUDY_SUITE"]
    src = suite.import_source("فيزياء", PHYSICS, subject="فيزياء")
    suite.generate_flashcards(src["id"], count=4)

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("اعمل نسخة موحدة")
    assert log["launched"][-1][0] == "snapshot_create" and not log["errors"]
    text = str(log["results"][-1][1])
    assert "اللقطة الموحدة" in text and "بصمة" in text

    snapshot_path = suite.create_unified_snapshot()["path"]
    assert run(f"افحص النسخة الموحدة: {snapshot_path}")
    assert log["launched"][-1][0] == "snapshot_verify" and not log["errors"]
    assert "سليمة" in str(log["results"][-1][1])

    suite._rows("flashcards")[0]
    cards = suite._rows("flashcards")
    cards[0]["question"] = "تخريب"
    suite._save_rows("flashcards", cards)
    assert run(f"استعد النسخة الموحدة: {snapshot_path}")
    assert log["launched"][-1][0] == "snapshot_restore" and not log["errors"]
    assert "رجعوا متطابقين" in str(log["results"][-1][1])
    assert suite._rows("flashcards")[0]["question"] != "تخريب"

    missing = tmp_path / "لا-يوجد.sqlite"
    assert run(f"استعد النسخة الموحدة: {missing}")
    assert log["errors"] and "غير موجود" in str(log["errors"][-1][1])
