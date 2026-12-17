# -*- coding: utf-8 -*-
"""اختبارات محفوظات شات الرفيق (نظام #21) — بلا شبكة ولا جهاز.

الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
التشغيل: python -m pytest tests/test_loky_link_chat_history.py -q
"""
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
for candidate in (REPO, REPO / "modules" / "study", REPO / "modules" / "core" / "integrations"):
    if str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from loky_link_chat_history import CompanionChatHistory, ChatHistoryError  # noqa: E402


def hist(tmp_path, name="chat", **kwargs):
    return CompanionChatHistory(tmp_path / name, **kwargs)


# ---------- الإلحاق ----------

def test_append_roundtrip(tmp_path):
    h = hist(tmp_path)
    row = h.append("outgoing", "خطة اليوم؟", "dev-1", attachment_count=1)
    assert row["direction"] == "outgoing"
    assert row["text"] == "خطة اليوم؟"
    assert row["attachments"] == 1
    rows = h.recent()
    assert [r["text"] for r in rows] == ["خطة اليوم؟"]


def test_text_normalized_and_capped(tmp_path):
    h = hist(tmp_path)
    row = h.append("incoming", "  نص   متعدد  ", )
    assert row["text"] == "نص متعدد"
    with pytest.raises(ChatHistoryError):
        h.append("incoming", "ن" * 4001)


def test_blank_rejected(tmp_path):
    h = hist(tmp_path)
    for bad in ("", "   ", None):
        with pytest.raises(ChatHistoryError):
            h.append("outgoing", bad)


def test_direction_closed(tmp_path):
    h = hist(tmp_path)
    with pytest.raises(ChatHistoryError):
        h.append("sideways", "نص")
    with pytest.raises(ChatHistoryError):
        h.append("", "نص")


def test_attachment_bounds(tmp_path):
    h = hist(tmp_path)
    h.append("outgoing", "نص", attachment_count=0)
    h.append("outgoing", "نص", attachment_count=4)
    with pytest.raises(ChatHistoryError):
        h.append("outgoing", "نص", attachment_count=5)
    with pytest.raises(ChatHistoryError):
        h.append("outgoing", "نص", attachment_count=-1)


def test_device_id_capped(tmp_path):
    h = hist(tmp_path)
    row = h.append("outgoing", "نص", device_id="d" * 100)
    assert len(row["device_id"]) == 64


# ---------- القراءة ----------

def test_recent_newest_first(tmp_path):
    h = hist(tmp_path)
    h.append("outgoing", "أول")
    h.append("incoming", "ثاني")
    h.append("outgoing", "ثالث")
    assert [r["text"] for r in h.recent()] == ["ثالث", "ثاني", "أول"]
    assert [r["text"] for r in h.recent(direction="incoming")] == ["ثاني"]


def test_recent_limit_bounds(tmp_path):
    h = hist(tmp_path)
    for i in range(5):
        h.append("outgoing", "ر" + str(i))
    assert len(h.recent(limit=3)) == 3
    assert len(h.recent(limit=0)) == 1
    assert len(h.recent(limit=999)) == 5
    assert len(h.recent(limit="x")) == 5


def test_recent_bad_direction(tmp_path):
    h = hist(tmp_path)
    with pytest.raises(ChatHistoryError):
        h.recent(direction="up")


# ---------- الدوران والمتانة ----------

def test_rotation_keeps_last_n(tmp_path):
    h = hist(tmp_path, max_messages=60)
    for i in range(80):
        h.append("outgoing", "م" + str(i))
    assert h.count() == 60
    assert h.recent(1)[0]["text"] == "م79"
    assert h.recent(60)[-1]["text"] == "م20"


def test_capacity_bounds(tmp_path):
    for bad in (49, 2001):
        with pytest.raises(ValueError):
            hist(tmp_path, "c" + str(bad), max_messages=bad)


def test_corrupt_lines_skipped(tmp_path):
    h = hist(tmp_path)
    h.append("outgoing", "سليم")
    with open(h.file, "a", encoding="utf-8") as handle:
        handle.write("{broken\n")
        handle.write("\n")
        handle.write('{"direction": "nonsense"}\n')
    rows = h.recent()
    assert [r["text"] for r in rows] == ["سليم"]


def test_clear_removes_all(tmp_path):
    h = hist(tmp_path)
    h.append("outgoing", "أ")
    h.append("incoming", "ب")
    assert h.clear() == 2
    assert h.count() == 0
    assert h.recent() == []


def test_reopen_keeps_history(tmp_path):
    h = hist(tmp_path)
    h.append("outgoing", "محفوظ")
    reopened = hist(tmp_path)
    assert reopened.recent()[0]["text"] == "محفوظ"
