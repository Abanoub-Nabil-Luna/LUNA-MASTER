# -*- coding: utf-8 -*-
"""اختبارات LOKY-134 — الجدولة التكيفية (بلا حزمة fsrs — حقن كامل)."""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
STUDY = REPO / "modules" / "study"
for p in (str(REPO), str(STUDY)):
    if p not in sys.path:
        sys.path.insert(0, p)

import loky_adaptive_scheduler as las  # noqa: E402

NOW = datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc)


def card(due_iso):
    return {"card_id": "c1", "due": due_iso}


class FakeCard:
    def __init__(self, d):
        self.d = d

    @classmethod
    def from_dict(cls, d):
        return cls(d)

    def to_dict(self):
        return {**self.d, "due": "2026-12-14T00:00:00+00:00"}


class FakeScheduler:
    def review_card(self, card_obj, rating):
        assert rating in (1, 2, 3, 4)
        return card_obj, object()


class FakeFsrs:
    Card = FakeCard
    Scheduler = FakeScheduler


def test_feature_identity():
    assert "LOKY-134" in (las.__doc__ or "")


def test_rating_from_answer():
    assert las.rating_from_answer(True) == 3
    assert las.rating_from_answer(False) == 1
    assert las.rating_from_answer(True, "easy") == 4
    assert las.rating_from_answer(False, "again") == 1
    assert las.rating_from_answer(True, "غير معروف") == 3  # تقرير ذات غير مفهوم = الافتراضي


def test_due_status_buckets():
    assert las.due_status(card("2026-12-09T00:00:00+00:00"), NOW) == "overdue"
    assert las.due_status(card("2026-12-10T18:00:00+00:00"), NOW) == "due_soon"
    assert las.due_status(card("2026-12-20T00:00:00+00:00"), NOW) == "scheduled"


def test_sort_queue_overdue_first():
    cards = [
        card("2026-12-20T00:00:00+00:00"),
        card("2026-12-08T00:00:00+00:00"),  # متأخرة
        card("2026-12-11T00:00:00+00:00"),
        card("2026-12-05T00:00:00+00:00"),  # الأكثر تأخرًا
    ]
    order = [c["due"][:10] for c in las.sort_queue(cards, NOW)]
    assert order == ["2026-12-05", "2026-12-08", "2026-12-11", "2026-12-20"]


def test_adapter_unavailable_is_honest():
    out = las.FsrsAdapter(fsrs_module=None).review({"due": "2026-12-01T00:00:00+00:00"}, "good")
    assert out["status"] == "unavailable_needs_setup"


def test_adapter_reviews_with_injected_fsrs():
    adapter = las.FsrsAdapter(fsrs_module=FakeFsrs)
    out = adapter.review({"card_id": "c1", "due": "2026-12-01T00:00:00+00:00"}, "good")
    assert out["status"] == "ok" and out["rating"] == 3
    assert out["card"]["card_id"] == "c1"


def test_adapter_rejects_bad_rating_honestly():
    adapter = las.FsrsAdapter(fsrs_module=FakeFsrs)
    try:
        adapter.review({"due": "2026-12-01T00:00:00+00:00"}, 9)
        raised = False
    except (AssertionError, ValueError, KeyError):
        raised = True
    assert raised
