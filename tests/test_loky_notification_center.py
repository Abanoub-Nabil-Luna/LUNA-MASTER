# -*- coding: utf-8 -*-
"""اختبارات LOKY-063 — مركز الإشعارات الذكي."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_notification_center as lnc  # noqa: E402


def make_center(quiet=None, max_batch=5):
    sent = []
    center = lnc.NotificationCenter(
        dispatcher=lambda n: sent.append(n),
        quiet_hours=quiet, max_batch=max_batch,
    )
    return center, sent


def test_feature_identity():
    assert "LOKY-063" in (lnc.__doc__ or "")


def test_push_and_priority_order():
    c, sent = make_center()
    c.push(lnc.Notification("n1", "عادي", priority=lnc.NORMAL))
    c.push(lnc.Notification("n2", "عاجل", priority=lnc.HIGH))
    c.push(lnc.Notification("n3", "حرج", priority=lnc.CRITICAL))
    r = c.flush(12.0)
    assert r.delivered == ["n3", "n2", "n1"] and len(sent) == 3
    assert c.pending_count() == 0


def test_coalescing_dedupes():
    c, _ = make_center()
    c.push(lnc.Notification("n1", "تحديث", dedupe_key="update"))
    r = c.push(lnc.Notification("n2", "تحديث ثانٍ", dedupe_key="update"))
    assert r["action"] == "coalesced" and c.pending_count() == 1
    c2, sent2 = make_center()
    c2.push(lnc.Notification("n1", "أ", dedupe_key="k"))
    c2.push(lnc.Notification("n2", "ب", dedupe_key="k"))
    c2.flush(12.0)
    assert len(sent2) == 1 and "ب" in sent2[0].body and "أ" in sent2[0].body


def test_quiet_hours_defer_non_critical():
    c, sent = make_center(quiet=(0.0, 7.0))
    c.push(lnc.Notification("n1", "عادي", priority=lnc.NORMAL))
    c.push(lnc.Notification("n2", "حرج", priority=lnc.CRITICAL))
    r = c.flush(3.0)   # داخل ساعات الهدوء
    assert r.delivered == ["n2"] and r.deferred == ["n1"] and c.pending_count() == 1
    r2 = c.flush(12.0)  # بعد الهدوء
    assert r2.delivered == ["n1"]


def test_flagged_notif_crosses_quiet():
    c, sent = make_center(quiet=(0.0, 7.0))
    c.push(lnc.Notification("n1", "مهم لكن غير حرج", priority=lnc.NORMAL,
                            deliverable_in_quiet=True))
    r = c.flush(3.0)
    assert r.delivered == ["n1"]


def test_max_batch_limits():
    c, sent = make_center(max_batch=2)
    for i in range(4):
        c.push(lnc.Notification(f"n{i}", f"إشعار {i}", priority=lnc.NORMAL))
    r = c.flush(12.0)
    assert len(r.delivered) == 2 and c.pending_count() == 2


def test_quiet_across_midnight():
    c, _ = make_center(quiet=(22.0, 6.0))
    c.push(lnc.Notification("n1", "عادي"))
    assert c._in_quiet(23.0) is True
    assert c._in_quiet(12.0) is False


def test_invalid_priority_rejected():
    c, _ = make_center()
    try:
        c.push(lnc.Notification("n1", "س", priority=99))
        assert False
    except ValueError:
        pass
