# -*- coding: utf-8 -*-
"""اختبارات سجل تدقيق الرفيق (نظام #21) — بلا شبكة ولا جهاز.

الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
التشغيل: python -m pytest tests/test_loky_link_audit.py -q
"""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
for candidate in (REPO, REPO / "modules" / "study", REPO / "modules" / "core" / "integrations"):
    if str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from loky_link_audit import CompanionAuditLog, EVENT_TYPES, _redact  # noqa: E402


def log(tmp_path, name="audit"):
    return CompanionAuditLog(tmp_path / name)


# ---------- الإلحاق والقراءة ----------

def test_append_and_recent_newest_first(tmp_path):
    s = log(tmp_path)
    s.append("device_paired", "code accepted", "dev-1")
    s.append("attachment_saved", "image/jpeg 3KB", "dev-1")
    rows = s.recent()
    assert [r["type"] for r in rows] == ["attachment_saved", "device_paired"]
    assert all(r["device_id"] == "dev-1" for r in rows)


def test_unknown_type_rejected(tmp_path):
    s = log(tmp_path)
    with pytest.raises(ValueError):
        s.append("mystery_event")
    with pytest.raises(ValueError):
        s.append("")


def test_known_types_constant():
    assert "device_paired" in EVENT_TYPES
    assert "signature_rejected" in EVENT_TYPES
    assert "voice_saved" in EVENT_TYPES
    assert len(EVENT_TYPES) == 10


def test_type_filter(tmp_path):
    s = log(tmp_path)
    s.append("device_paired")
    s.append("voice_saved")
    s.append("voice_saved")
    assert len(s.recent(event_type="voice_saved")) == 2
    assert len(s.recent(event_type="device_paired")) == 1
    with pytest.raises(ValueError):
        s.recent(event_type="nonsense")


def test_recent_limit_bounds(tmp_path):
    s = log(tmp_path)
    for i in range(5):
        s.append("voice_saved", "د" + str(i))
    assert len(s.recent(limit=2)) == 2
    assert len(s.recent(limit=0)) == 1
    assert len(s.recent(limit=1000)) == 5
    assert len(s.recent(limit="x")) == 5


def test_count_by_type(tmp_path):
    s = log(tmp_path)
    s.append("device_paired")
    s.append("voice_saved")
    s.append("voice_saved")
    counts = s.count_by_type()
    assert counts["voice_saved"] == 2
    assert counts["device_paired"] == 1


# ---------- التنقية ----------

def test_hex_secrets_redacted(tmp_path):
    s = log(tmp_path)
    row = s.append("signature_rejected", "bad sig deadbeefdeadbeefdeadbeef header")
    assert "deadbeef" not in row["detail"]
    assert "[أُزيل]" in row["detail"]


def test_pairing_codes_redacted(tmp_path):
    s = log(tmp_path)
    row = s.append("device_paired", "used code ABCDEFG")
    assert "ABCDEFG" not in row["detail"]
    assert "[رمز]" in row["detail"]


def test_long_base64_redacted(tmp_path):
    s = log(tmp_path)
    b64 = "QUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVphYmNkZWY="
    row = s.append("attachment_rejected", "payload " + b64)
    assert b64 not in row["detail"]


def test_long_detail_truncated_with_marker(tmp_path):
    s = log(tmp_path)
    row = s.append("attachment_rejected", "x" * 300)
    assert len(row["detail"]) <= 81
    assert row["detail"].endswith("…")


def test_normal_detail_survives(tmp_path):
    s = log(tmp_path)
    row = s.append("voice_saved", "مدة 12 ثانية")
    assert row["detail"] == "مدة 12 ثانية"


def test_redact_unit():
    assert _redact("a\n\n  b") == "a b"
    assert _redact(None) == ""
    assert _redact("0123456789abcdef0123") == "[أُزيل]"


# ---------- الدوران والمتانة ----------

def test_rotation_keeps_last_n(tmp_path):
    s = CompanionAuditLog(tmp_path / "audit", max_events=20)
    for i in range(25):
        s.append("voice_saved", "ر" + str(i))
    assert s.size() == 20
    assert s.recent(1)[0]["detail"] == "ر24"
    assert s.recent(20)[-1]["detail"] == "ر5"


def test_capacity_bounds(tmp_path):
    for bad in (9, 2001):
        with pytest.raises(ValueError):
            CompanionAuditLog(tmp_path / ("a" + str(bad)), max_events=bad)


def test_corrupt_lines_skipped(tmp_path):
    s = log(tmp_path)
    keep = s.append("device_paired", "سليم")
    with open(s.file, "a", encoding="utf-8") as handle:
        handle.write("{broken\n")
        handle.write("\n")
    rows = s.recent()
    assert [r["type"] for r in rows] == ["device_paired"]
    assert rows[0]["detail"] == "سليم"


def test_device_id_capped(tmp_path):
    s = log(tmp_path)
    row = s.append("device_paired", device_id="d" * 100)
    assert len(row["device_id"]) == 64


def test_file_is_jsonl(tmp_path):
    s = log(tmp_path)
    s.append("device_paired", "أ")
    s.append("voice_saved", "ب")
    lines = [json.loads(line) for line in s.file.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(lines) == 2
    assert lines[0]["detail"] == "أ"
