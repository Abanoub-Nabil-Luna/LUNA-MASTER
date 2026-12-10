# -*- coding: utf-8 -*-
"""اختبارات LOKY-089 — التوثيق التلقائي."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_auto_documentation as lad  # noqa: E402


def test_feature_identity():
    assert "LOKY-089" in (lad.__doc__ or "")


def test_groups_by_type_and_orders():
    doc = lad.generate_session_doc({
        "title": "جلسة المراجعة",
        "date": "2026-12-10",
        "events": [
            {"type": "command", "detail": "فتح المحرر"},
            {"type": "note", "detail": "التركيز كان جيدًا"},
            {"type": "command", "detail": "تشغيل الاختبارات"},
            {"type": "file", "detail": "report.docx"},
        ],
    })
    assert "# توثيق الجلسة: جلسة المراجعة" in doc
    assert "## أوامر نُفِّذت" in doc
    assert doc.index("فتح المحرر") < doc.index("تشغيل الاختبارات")
    assert "- report.docx" in doc
    assert "(4 حدثًا)" in doc


def test_empty_details_skipped_and_honest_footer():
    doc = lad.generate_session_doc({
        "title": "فاضية",
        "events": [{"type": "note", "detail": "   "}],
    })
    assert doc.endswith("بلا فهم لغوي ولا LLM.")
    assert "## ملاحظات" not in doc
