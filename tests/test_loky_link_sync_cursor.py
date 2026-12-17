# -*- coding: utf-8 -*-
"""اختبارات مؤشر المزامنة — pytest محلي خالص."""

import pytest

from modules.core.loky_link_sync_cursor import SyncCursorError, SyncCursors


def test_advance_forward_only():
    c = SyncCursors()
    assert c.get("messages") == 0
    assert c.advance("messages", 100) == 100
    assert c.advance("messages", 150) == 150
    with pytest.raises(SyncCursorError):
        c.advance("messages", 149)  # تراجع
    assert c.get("messages") == 150


def test_kind_validation():
    c = SyncCursors()
    with pytest.raises(SyncCursorError):
        c.get("bogus")
    with pytest.raises(SyncCursorError):
        c.advance("bogus", 1)
    with pytest.raises(SyncCursorError):
        c.advance("messages", -1)
    with pytest.raises(SyncCursorError):
        c.advance("messages", 10 ** 13)
    with pytest.raises(SyncCursorError):
        c.advance("messages", "50")


def test_reset_and_snapshot():
    c = SyncCursors()
    c.advance("messages", 10)
    c.advance("attachments", 20)
    snap = c.snapshot()
    assert snap == {"messages": 10, "attachments": 20, "settings": 0}
    c.reset("messages")
    assert c.get("messages") == 0
    c2 = SyncCursors()
    c2.restore(snap)
    assert c2.get("attachments") == 20


def test_restore_validation():
    c = SyncCursors()
    with pytest.raises(SyncCursorError):
        c.restore({"messages": -5})
    with pytest.raises(SyncCursorError):
        c.restore({"messages": 10 ** 13})
    c.restore({"bogus": 5, "settings": 7})  # المجهول يُهمَل بصمت
    assert c.get("settings") == 7
    assert "bogus" not in c.snapshot()


def test_pending_kinds():
    c = SyncCursors()
    c.advance("messages", 100)
    pending = c.pending_kinds({"messages": 150, "attachments": 5, "settings": 0})
    assert sorted(pending) == ["attachments", "settings"]
    assert c.pending_kinds({"messages": 100}) is None
