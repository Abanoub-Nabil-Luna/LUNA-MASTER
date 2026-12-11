# -*- coding: utf-8 -*-
"""اختبارات LOKY-087 — فهم الأخطاء من الصور (بدون OCR حقيقي ولا صور)."""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
VISION = REPO / "modules" / "vision"
for p in (str(REPO), str(VISION)):
    if p not in sys.path:
        sys.path.insert(0, p)

import luna_screen_ocr as ocr  # noqa: E402


def fake_engine(lines):
    def engine(_image_path):
        return [[0, text, 0.99] for text in lines]
    return engine


def raising_loader():
    raise ImportError("rapidocr not installed")


def test_feature_identity():
    assert ocr.FEATURE_ID == "LOKY-087"
    assert ocr.FEATURE_NAME == "فهم الأخطاء من الصور"
    assert "LOKY-087" in (ocr.__doc__ or "")


def test_deps_report_reflects_loader():
    assert ocr.deps_available(lambda: object()) == {"rapidocr": True}
    assert ocr.deps_available(raising_loader) == {"rapidocr": False}
    assert ocr.deps_available(lambda: None) == {"rapidocr": False}


def test_analyze_without_deps_returns_setup_guide():
    out = ocr.analyze_screenshot(raising_loader, "screen.png")
    assert out["state"] == ocr.STATE_NEEDS_SETUP
    assert out["setup_guide"] == ocr.SETUP_GUIDE
    out2 = ocr.analyze_screenshot(lambda: None, "screen.png")
    assert out2["state"] == ocr.STATE_NEEDS_SETUP


def test_empty_ocr_returns_honest_empty_state():
    report = ocr.build_error_report(["   ", ""])
    assert report["state"] == ocr.STATE_EMPTY
    assert report["findings"] == []


def test_traceback_classification_and_severity():
    lines = [
        "Traceback (most recent call last):",
        '  File "main.py", line 42, in run',
        "MemoryError: unable to allocate",
    ]
    report = ocr.build_error_report(lines)
    assert report["state"] == ocr.STATE_OK
    kinds = report["error_kinds"]
    assert "traceback_python" in kinds and "stack_frame" in kinds and "exception_python" in kinds
    assert report["overall_severity"] == "high"
    assert report["findings"][0]["suggestion_ar"]


def test_http_and_dialog_detection():
    report = ocr.build_error_report(["Request failed: 403 Forbidden", "خطأ في الاتصال"])
    kinds = report["error_kinds"]
    assert "http_status" in kinds and "windows_dialog" in kinds
    assert report["overall_severity"] in {"medium", "low"}


def test_plain_lines_produce_no_findings():
    report = ocr.build_error_report(["كل شيء يعمل بشكل طبيعي", "ready"])
    assert report["state"] == ocr.STATE_OK
    assert report["findings"] == []
    assert report["overall_severity"] == "info"


def test_extract_text_handles_engine_shapes():
    engine = fake_engine(["سطر أول", "Error: boom"])
    lines = ocr.extract_text(engine, "x.png")
    assert lines == ["سطر أول", "Error: boom"]
    raw_string_engine = lambda _p: ["a", ("b", 0.5), "", ["nested", "c"]]
    assert ocr.extract_text(raw_string_engine, "x.png") == ["a", "b", "nested"]
    rapid_shape_engine = lambda _p: [[[10, 10], [20, 20]], ("نص داخل صندوق", 0.92)]
    assert ocr.extract_text(rapid_shape_engine, "x.png") == ["نص داخل صندوق"]


def test_max_lines_env_cap(monkeypatch):
    monkeypatch.setenv("LUNA_OCR_MAX_LINES", "3")
    report = ocr.build_error_report([f"Exception {i}" for i in range(10)])
    assert report["total_lines"] == 3


def test_full_flow_with_injected_engine():
    engine = fake_engine([
        "Traceback (most recent call last):",
        '  File "app.py", line 10, in main',
        "ValueError: bad input",
    ])
    out = ocr.analyze_screenshot(lambda: engine, "screenshot.png")
    assert out["state"] == ocr.STATE_OK
    assert out["feature_id"] == "LOKY-087"
    assert out["total_lines"] == 3
    assert any(f["kind"] == "exception_python" for f in out["findings"])
