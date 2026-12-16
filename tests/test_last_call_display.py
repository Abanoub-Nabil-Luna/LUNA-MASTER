# -*- coding: utf-8 -*-
"""اختبارات تنسيق ملخص آخر نداء — نظام #26."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "modules" / "core"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from modules.ui.last_call_display import format_last_call


def test_formats_full_summary_with_estimated_cost():
    text = format_last_call(
        {"provider": "groq", "model": "llama-3.3-70b", "fallback_used": True,
         "ok": True, "total_seconds": 2.45},
        {"status": "ok", "cost_usd": 0.0012, "approximate": True, "note": "..."},
    )
    assert "groq/llama-3.3-70b" in text
    assert "2.5ث" in text
    assert "fallback" in text
    assert "تكلفة تقديرية ≈0.0012$ (تقريبية)" in text


def test_honest_cost_note_when_provider_declared_no_usage():
    text = format_last_call(
        {"provider": "gemini", "model": "gemini-2.0-flash", "fallback_used": False,
         "ok": True, "total_seconds": 1.0},
        {"status": "no_usage", "note": "المزود لم يعلن استخدام توكنات في آخر نداء — لا تقدير تكلفة."},
    )
    assert "التكلفة: المزود لم يعلن" in text
    assert "≈" not in text, "بلا استخدام مُعلن لا يظهر رقم تكلفة مخترع"


def test_empty_or_malformed_inputs_render_empty_string():
    assert format_last_call({}, {}) == ""
    assert format_last_call(None, None) == ""
    assert format_last_call("bad", {"status": "ok", "cost_usd": 1}) == ""
    assert format_last_call({"model": "m"}, "bad") .startswith("آخر نداء")
