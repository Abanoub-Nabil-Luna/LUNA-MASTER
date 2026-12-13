# -*- coding: utf-8 -*-
"""اختبارات توحيد محرك المراجعة على FSRS — حزمة حقيقية وترحيل بيانات فعلي."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
STUDY = REPO / "modules" / "study"
for p in (str(REPO), str(STUDY)):
    if p not in sys.path:
        sys.path.insert(0, p)

import loky_adaptive_scheduler as las  # noqa: E402
from loky_study_suite import StudySuite, _parse_dt  # noqa: E402


def _legacy_card(card_id: str, *, repetitions=0, interval_days=0, ease=2.5,
                 reviews=0, due_at=None, last_reviewed_at=None, lapses=0):
    return {"id": card_id, "source_id": "s1", "source_name": "مذكرة",
            "question": "س", "answer": "ج", "difficulty": "medium",
            "repetitions": repetitions, "interval_days": interval_days, "ease": ease,
            "due_at": due_at or datetime.now().astimezone().isoformat(timespec="seconds"),
            "last_reviewed_at": last_reviewed_at, "reviews": reviews, "lapses": lapses,
            "created_at": "2020-01-01T00:00:00"}


def test_rating_from_quality_maps_anki_scale_to_fsrs():
    assert las.rating_from_quality(0) == 1
    assert las.rating_from_quality(1) == 1
    assert las.rating_from_quality(2) == 2
    assert las.rating_from_quality(3) == 3
    assert las.rating_from_quality(4) == 4
    assert las.rating_from_quality(5) == 4
    with pytest.raises(ValueError):
        las.rating_from_quality(6)
    with pytest.raises(ValueError):
        las.rating_from_quality("خمسة")


def test_fsrs_review_rejects_state_without_numeric_card_id():
    fsrs = pytest.importorskip("fsrs")
    assert fsrs is not None
    with pytest.raises(ValueError):
        las.FsrsAdapter().review({"due": "2026-12-01T00:00:00+00:00"}, 3)


def test_real_fsrs_package_schedules_new_and_reviewed_cards(tmp_path):
    pytest.importorskip("fsrs")
    suite = StudySuite(tmp_path)
    suite._save_rows("flashcards", [_legacy_card("c1"), _legacy_card("c2")])
    reviewed = suite.review_flashcard("c1", 4)
    assert reviewed["reviews"] == 1
    assert reviewed["scheduler"] == "fsrs" and reviewed["sched_version"] == las.SCHED_VERSION
    state = reviewed["fsrs"]
    assert state["state"] == 2 and state["stability"] and state["stability"] > 1
    assert reviewed["interval_days"] >= 1
    assert _parse_dt(reviewed["due_at"]) > datetime.now().astimezone() + timedelta(hours=12)
    assert "ease" not in reviewed and "repetitions" not in reviewed


def test_failed_card_returns_in_about_ten_minutes_and_counts_lapse(tmp_path):
    pytest.importorskip("fsrs")
    suite = StudySuite(tmp_path)
    suite._save_rows("flashcards", [_legacy_card("c1")])
    suite.review_flashcard("c1", 4)
    suite.review_flashcard("c1", 4)
    card = suite.review_flashcard("c1", 1)
    gap = _parse_dt(card["due_at"]) - datetime.now().astimezone()
    assert card["lapses"] == 1
    assert timedelta(minutes=8) < gap < timedelta(minutes=12)


def test_leech_after_many_lapses(tmp_path):
    pytest.importorskip("fsrs")
    suite = StudySuite(tmp_path)
    suite._save_rows("flashcards", [_legacy_card("c1")])
    card = {}
    for _ in range(8):
        card = suite.review_flashcard("c1", 0)
    assert card["leech"] is True and card["lapses"] == 8


def test_scheduling_is_deterministic_without_fuzz(tmp_path):
    pytest.importorskip("fsrs")
    gaps = set()
    for run in range(2):
        suite = StudySuite(tmp_path / f"run{run}")
        suite._save_rows("flashcards", [_legacy_card("c1")])
        state = suite.review_flashcard("c1", 4)["fsrs"]
        gaps.add(round((_parse_dt(state["due"]) - _parse_dt(state["last_review"])).total_seconds()))
    assert len(gaps) == 1


def test_migration_backs_up_and_preserves_due_dates(tmp_path):
    pytest.importorskip("fsrs")
    root = tmp_path / "proj"
    root.mkdir()
    suite = StudySuite(root)
    due_old = "2026-01-05T08:00:00"
    last_old = "2025-12-20T08:00:00"
    suite._save_rows("flashcards", [
        _legacy_card("new1", due_at=due_old),
        _legacy_card("old1", repetitions=4, interval_days=10, ease=2.5,
                     reviews=4, due_at=due_old, last_reviewed_at=last_old),
    ])
    reopened = StudySuite(root)
    migrated = {x["id"]: x for x in reopened.list_flashcards()}
    backups = list(reopened.root.glob("flashcards.pre-fsrs-*.json"))
    assert len(backups) == 1
    backup_rows = json.loads(backups[0].read_text(encoding="utf-8"))
    assert all("fsrs" not in x for x in backup_rows) and len(backup_rows) == 2
    for card_id, card in migrated.items():
        assert card["sched_version"] == las.SCHED_VERSION and card["scheduler"] == "fsrs"
        assert isinstance(card["fsrs"], dict) and isinstance(card["fsrs"]["card_id"], int)
        assert _parse_dt(card["due_at"]).date().isoformat() == "2026-01-05"
    assert migrated["old1"]["fsrs"]["state"] == 2
    assert migrated["old1"]["fsrs"]["stability"] == pytest.approx(10.0)
    assert migrated["old1"]["fsrs"]["difficulty"] == pytest.approx(6.0)
    assert migrated["old1"]["fsrs"]["last_review"] is not None
    assert migrated["new1"]["fsrs"]["state"] == 1
    assert migrated["new1"]["fsrs"]["stability"] is None
    assert "ease" not in migrated["old1"] and "repetitions" not in migrated["old1"]
    assert reopened._migrate_flashcards_to_fsrs() == 0


def test_review_of_unmigrated_legacy_card_migrates_on_demand(tmp_path):
    pytest.importorskip("fsrs")
    suite = StudySuite(tmp_path)
    suite._save_rows("flashcards", [_legacy_card("c1", repetitions=3, interval_days=6,
                                                 ease=2.5, reviews=3, due_at="2020-01-01T00:00:00",
                                                 last_reviewed_at="2019-12-25T00:00:00")])
    card = suite.review_flashcard("c1", 3)
    assert card["fsrs"]["state"] in (1, 2, 3) and card["reviews"] == 4
    assert _parse_dt(card["due_at"]) > _parse_dt("2020-01-01T00:00:00")


def test_review_without_fsrs_package_is_honest(tmp_path, monkeypatch):
    monkeypatch.setattr(las, "_load_fsrs", lambda: None)
    suite = StudySuite(tmp_path)
    suite._save_rows("flashcards", [_legacy_card("c1")])
    with pytest.raises(Exception) as exc:
        suite.review_flashcard("c1", 4)
    assert "fsrs" in str(exc.value) and "6.3.4" in str(exc.value)
