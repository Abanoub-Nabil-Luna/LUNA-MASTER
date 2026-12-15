# -*- coding: utf-8 -*-
"""دفعة 8 — تقوية التغطية المتبقية: الرؤية الحاسوبية (#27)، الملفات والبيانات (#5)، الأرشيف الرقمي (#49)، وتثبيت نطاق الدمج (#33/#38 داخل الأنظمة المستوعبة).

هذه الاختبارات تستهدف الفروع غير المختبرة سابقًا في الكود الحقيقي: مرشحات PNG
الأربع وأنواع الألوان، تدهور التحليل الأمان للمدخلات التالفة، بوابة الموافقات
لبعثرة الماوس/لوحة المفاتيح، رفض مسارات التحليل غير الآمنة، وحدود قراءة ملفات
الدراسة، ودلالة قرارات الاحتفاظ بالأرشيف.
"""
from __future__ import annotations

import struct
import sys
import zlib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "modules" / "core"))

from loky_computer_agent import (  # noqa: E402
    ComputerAgent,
    LocalVision,
    _png_unfilter,
    analyze_image_bytes,
)
from loky_archive_index import ArchiveIndex  # noqa: E402
from integrations.luna_data_analysis import (  # noqa: E402
    DataAnalysisError,
    LunaDataAnalyzer,
)
from loky_study_ingest import MediaStudyError, read_study_document  # noqa: E402


# ============================================================ الرؤية الحاسوبية (27)
def _chunk(ctype: bytes, payload: bytes) -> bytes:
    return (struct.pack(">I", len(payload)) + ctype + payload
            + struct.pack(">I", zlib.crc32(ctype + payload) & 0xFFFFFFFF))


def _png(width: int, height: int, scanlines: bytes, *, color_type: int = 2,
         palette: bytes | None = None, bit_depth: int = 8, interlace: int = 0,
         idat_payload: bytes | None = None) -> bytes:
    ihdr = struct.pack(">IIBBBBB", width, height, bit_depth, color_type, 0, 0, interlace)
    data = b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
    if palette is not None:
        data += _chunk(b"PLTE", palette)
    payload = idat_payload if idat_payload is not None else zlib.compress(scanlines)
    data += _chunk(b"IDAT", payload) + _chunk(b"IEND", b"")
    return data


def test_png_unfilter_decodes_all_four_filter_types():
    sub = _png_unfilter(bytes([1, 10, 20, 5, 3]), 2, 1, 2)
    assert sub == [bytes([10, 20, 15, 23])]
    up = _png_unfilter(bytes([2, 0, 0, 0, 0]), 2, 1, 2)  # prev افتراضي أصفار
    assert up == [bytes([0, 0, 0, 0])]
    rows = bytes([0, 10, 20, 30, 3, 0, 0, 0])  # سابق [10,20,30] ثم Average بأصفار
    out = _png_unfilter(rows, 3, 2, 1)
    assert out[0] == bytes([10, 20, 30])
    assert out[1] == bytes([(0 + 10) >> 1, (5 + 20) >> 1, (12 + 30) >> 1])
    paeth = _png_unfilter(bytes([0, 5, 5, 4, 5, 5]), 2, 2, 1)
    assert paeth[0] == bytes([5, 5])
    assert paeth[1] == bytes([5 + 5, 5 + 10])  # pred = b ثم a
    with pytest.raises(ValueError):
        _png_unfilter(bytes([0, 1, 2]), 4, 1, 2)


def test_png_grayscale_full_analysis():
    row = bytes([0] + [200] * 4)
    data = _png(4, 4, row * 4, color_type=0)
    res = analyze_image_bytes(data)
    assert res["format"] == "png" and res["analysis"] == "full"
    assert res["width"] == 4 and res["height"] == 4
    assert res["avg_luma"] == pytest.approx(200 / 255, abs=0.01)
    assert res["brightness_class"] == "فاتحة"
    top = res["dominant_colors"][0]
    assert top["rgb"] == [204, 204, 204] and top["share"] == pytest.approx(1.0, abs=0.01)


def test_png_palette_uses_palette_colors():
    palette = struct.pack("BBB", 250, 10, 10) + struct.pack("BBB", 10, 10, 250)
    rows = bytes([0, 0, 0, 1, 1]) * 4
    data = _png(4, 4, rows, color_type=3, palette=palette)
    res = analyze_image_bytes(data)
    assert res["analysis"] == "full"
    top = res["dominant_colors"][0]
    assert top["rgb"] == [255, 0, 0] and top["share"] == pytest.approx(0.5, abs=0.01)


def test_png_interlaced_degrades_to_dimensions_only():
    data = _png(8, 8, b"\x00" * 64, interlace=1)
    res = analyze_image_bytes(data)
    assert res["analysis"] == "dimensions_only"
    assert "متداخل" in res["note"]


def test_png_unsupported_depth_degrades_without_crash():
    data = _png(4, 4, b"\x00" * 64, bit_depth=16)
    res = analyze_image_bytes(data)
    assert res["analysis"] == "dimensions_only" and "غير مدعوم" in res["note"]


def test_png_corrupt_idat_degrades_safely():
    data = _png(4, 4, b"", idat_payload=b"not-zlib-data")
    res = analyze_image_bytes(data)
    assert res["analysis"] == "dimensions_only" and "تعذر فك" in res["note"]


def test_png_missing_ihdr_returns_dimensions_only():
    data = b"\x89PNG\r\n\x1a\n" + _chunk(b"IEND", b"")
    res = analyze_image_bytes(data)
    assert res["format"] == "png" and res["analysis"] == "dimensions_only"


def test_jpeg_without_sof_marker_is_unsupported():
    jpeg = b"\xff\xd8" + b"\xff\xe0" + struct.pack(">H", 16) + b"\x00" * 14 + b"\xff\xd9"
    res = analyze_image_bytes(jpeg)
    assert res["format"] == "jpeg" and res["analysis"] == "unsupported"


def test_local_vision_reports_unsupported_format_honestly():
    text = LocalVision()("system", "q", b"\x00\x01\x02", json_mode=False)
    assert "غير مدعومة" in text or "تحليل محلي محدود" in text


class _FixedDriver:
    def __init__(self, size=(1000, 800)):
        self._size = size

    def size(self):
        return self._size


def _agent(driver=None):
    return ComputerAgent(driver or _FixedDriver(), vision=lambda *a: "{}",
                         confirm=lambda d: False)


def test_agent_to_px_clamps_to_fail_safe_corners():
    agent = _agent()
    assert agent._to_px(0, 0) == (2, 2)
    assert agent._to_px(1000, 1000) == (997, 797)
    assert agent._to_px(2000, -50) == (997, 2)


def test_agent_parse_extracts_only_valid_action_dicts():
    assert ComputerAgent._parse('حبيبي {"action":"click","x":1,"y":2} تمام')['action'] == 'click'
    assert ComputerAgent._parse('لا جيسون هنا') is None
    assert ComputerAgent._parse('{broken json') is None
    assert ComputerAgent._parse('[1,2,3]') is None
    assert ComputerAgent._parse('{"action": 5}') is None


def test_agent_needs_confirm_covers_all_sensitive_paths():
    agent = _agent()
    assert agent._needs_confirm({"action": "shell", "command": "dir"}) == "تنفيذ أمر نظام"
    assert agent._needs_confirm({"action": "click", "x": 1, "y": 2, "risk": "high"})
    assert agent._needs_confirm({"action": "key", "keys": "alt+f4"})
    assert agent._needs_confirm({"action": "type", "text": "password123"})
    assert agent._needs_confirm({"action": "click", "x": 1, "y": 2, "target": "زر حذف الملفات"})
    assert agent._needs_confirm({"action": "open_url", "url": "x.com", "thought": "هحذف الحساب"})
    assert agent._needs_confirm({"action": "click", "x": 1, "y": 2}) is None


def test_agent_action_signature_ignores_descriptive_fields():
    a1 = {"action": "click", "x": 10, "y": 20, "thought": "فكرة أولى"}
    a2 = {"action": "click", "x": 10, "y": 20, "thought": "فكرة تانية تمامًا"}
    a3 = {"action": "click", "x": 11, "y": 20}
    assert ComputerAgent._action_signature(a1) == ComputerAgent._action_signature(a2)
    assert ComputerAgent._action_signature(a1) != ComputerAgent._action_signature(a3)


def test_agent_execute_denies_through_central_gate(monkeypatch):
    import luna_gate
    from modules.foundation.permissions import PermissionDenied

    def _deny(permission, desc, origin=None):
        raise PermissionDenied(f"مرفوض: {permission}")

    monkeypatch.setattr(luna_gate, "require", _deny)
    out = _agent()._execute({"action": "click", "x": 5, "y": 5})
    assert out.startswith("DENIED by central permissions")


# ============================================================ الملفات والبيانات (5)
def test_data_analysis_rejects_directories_wildcards_and_missing(tmp_path):
    analyzer = LunaDataAnalyzer(tmp_path)
    with pytest.raises(DataAnalysisError, match="ليس ملفًا"):
        analyzer.correlations(str(tmp_path))
    with pytest.raises(DataAnalysisError, match="wildcard"):
        analyzer.resolve_local_dataset(str(tmp_path / "بيانات*.csv"))
    with pytest.raises(DataAnalysisError, match="غير موجود"):
        analyzer.correlations(str(tmp_path / "غير-موجود.csv"))


def test_data_analysis_rejects_paths_outside_allowed_roots(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    private = tmp_path / "home"
    private.mkdir()
    secret = private / "secret.csv"
    secret.write_text("v\n1\n", encoding="utf-8")
    with pytest.raises(DataAnalysisError, match="لخصوصية البيانات"):
        LunaDataAnalyzer(project, home=private).correlations(str(secret))


def test_study_ingest_rejects_missing_unsupported_and_oversized(tmp_path):
    with pytest.raises(MediaStudyError, match="اختر ملفًا موجودًا"):
        read_study_document(tmp_path / "مش-موجود.txt")
    exe = tmp_path / "برنامج.exe"
    exe.write_bytes(b"MZ")
    with pytest.raises(MediaStudyError, match="غير مدعومة"):
        read_study_document(exe)
    big = tmp_path / "ضخم.txt"
    with big.open("wb") as fh:
        fh.seek(36 * 1024 * 1024)
        fh.write(b"\0")
    with pytest.raises(MediaStudyError, match="أكبر من الحد"):
        read_study_document(big)


# ============================================================ الأرشيف الرقمي (49)
def _make_index(tmp_path):
    return ArchiveIndex(tmp_path / 'archive.sqlite3', allowed_roots=[tmp_path])


def _indexed(tmp_path, name, idx, age_days=90, tag='تقارير'):
    import sqlite3
    import time as _time
    from datetime import datetime, timedelta, timezone
    f = tmp_path / name
    f.write_text('x' * 10, encoding='utf-8')
    idx.index_file(f, tags=[tag])
    old = (datetime.now(timezone.utc) - timedelta(days=age_days)).isoformat()
    con = sqlite3.connect(tmp_path / 'archive.sqlite3')
    con.execute('UPDATE archive_items SET indexed_at = ? WHERE path = ?',
                (old, str(f.resolve())))
    con.commit()
    con.close()
    _ = _time
    return f


def test_retention_dismiss_excludes_and_delete_approved_never_deletes(tmp_path):
    idx = _make_index(tmp_path)
    f1 = _indexed(tmp_path, 'أول.txt', idx)
    f2 = _indexed(tmp_path, 'ثاني.txt', idx)
    idx.record_retention_decision(f1, 'dismiss', note='لسه محتاجه')
    pending = idx.pending_retention_candidates(older_than_days=30)
    assert [c['path'] for c in pending] == [str(f2.resolve())]

    before = f2.read_bytes()
    assert idx.record_retention_decision(f2, 'delete_approved')['status'] == 'ok'
    assert f2.exists() and f2.read_bytes() == before
    history = idx.retention_history(f2)
    assert [h['decision'] for h in history] == ['delete_approved']


def test_retention_history_preserves_every_decision_in_order(tmp_path):
    idx = _make_index(tmp_path)
    f = _indexed(tmp_path, 'مفهرس.txt', idx)
    for decision in ('keep', 'archive', 'keep'):
        assert idx.record_retention_decision(f, decision)['status'] == 'ok'
    assert [h['decision'] for h in idx.retention_history(f)] == ['keep', 'archive', 'keep']
    assert idx.retention_history(f)[-1].get('decided_at')


def test_retention_note_is_capped_and_persisted(tmp_path):
    idx = _make_index(tmp_path)
    f = _indexed(tmp_path, 'ملاحظات.txt', idx)
    res = idx.record_retention_decision(f, 'archive', note='م' * 1000)
    assert res['status'] == 'ok' and res['persisted']
    reloaded = _make_index(tmp_path)
    assert len(reloaded.retention_history(f)[-1]['note']) == 300


# ============================================ نطاق الدمج داخل الأنظمة المستوعبة (33/38)
def test_creative_requests_classify_into_cognitive_core_pipeline():
    from loky_cognition import classify
    for text in ("اقتراح لي أفكار قصة جديدة", "اكتب لي قصيدة عن البحر"):
        c = classify(text)
        assert c.kind == "creative"


def test_time_intelligence_scope_lives_in_study_streak(tmp_path):
    from datetime import date

    sys.path.insert(0, str(REPO / "modules" / "study"))
    from loky_streak import StudyStreak

    today = date.today()
    streak = StudyStreak(tmp_path / "streak.json")
    streak.record(today)
    summary = streak.summary(today)
    assert summary["studied_today"] and summary["current"] >= 1
