# -*- coding: utf-8 -*-
"""اختبارات التكامل: سجل إشعارات الرفيق كمعالج افتراضي (نظام #21).

الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
التشغيل: python -m pytest tests/test_loky_link_notifications_default.py -q
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for candidate in (REPO, REPO / "modules" / "study", REPO / "modules" / "core" / "integrations"):
    if str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

import loky_link  # noqa: E402
from loky_companion_notifications import CompanionNotificationStore  # noqa: E402


def test_default_store_registered_and_serves_recent(tmp_path):
    mgr = loky_link.LinkManager(tmp_path / "base", {})
    try:
        row = mgr.notifications_store.add("تذكير", "جلسة مراجعة", source="study")
        rows = mgr.h["notifications_recent"](10)
        assert isinstance(rows, list) and len(rows) == 1
        got = rows[0]
        for key in ("id", "title", "body", "source", "created_at", "read"):
            assert key in got
        assert got["id"] == row["id"]
        assert got["read"] is False
    finally:
        mgr.stop()


def test_app_handler_wins_over_default(tmp_path):
    mgr = loky_link.LinkManager(tmp_path / "base", {"notifications_recent": lambda limit: [{"custom": True}]})
    try:
        assert mgr.h["notifications_recent"](5) == [{"custom": True}]
        # السجل الافتراضي موجود لكنه غير مستخدم بعد التسجيل الخارجي.
        assert mgr.notifications_store.recent() == []
    finally:
        mgr.stop()


def test_default_recent_limit_bounded(tmp_path):
    mgr = loky_link.LinkManager(tmp_path / "base", {})
    try:
        for i in range(4):
            mgr.notifications_store.add("ن" + str(i))
        assert len(mgr.h["notifications_recent"](2)) == 2
        assert len(mgr.h["notifications_recent"](0)) == 1
        assert len(mgr.h["notifications_recent"](1000)) == 4
    finally:
        mgr.stop()


def test_wiring_markers_in_source():
    source = Path(loky_link.__file__).read_text(encoding="utf-8")
    assert 'if "notifications_recent" not in self.h' in source
    assert 'self.h["notifications_recent"] = self._default_notifications_recent' in source
    assert "self.notifications_store = CompanionNotificationStore(" in source


def test_store_isolated_folder(tmp_path):
    mgr = loky_link.LinkManager(tmp_path / "base", {})
    try:
        assert mgr.notifications_store.base.name == "notifications"
        assert mgr.uploads.base.name == "uploads"
        assert mgr.attachments.base.name == "attachments"
    finally:
        mgr.stop()
