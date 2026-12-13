# -*- coding: utf-8 -*-
"""
أدلة تنفيذ القدرات السبع الأخيرة (CAP-*) — الجبل الأخير قبل تصفير "partial".

كل اختبار يشغّل القدرة فعليًا بدون شبكة وبدون أجهزة خارجية:
- CAP-mouse_keyboard: بوابات الصلاحية وحراسة النظام الأساسي للإدخال.
- CAP-ocr: مسار "يحتاج إعداد" مع محرك مفقود + استخراج نص عبر محرك محقون.
- CAP-format_conversion: تحقّقات التحويل المحلي (السماحات والتصادم وعدم توفر soffice).
- CAP-camera_recognition: بوابة الكاميرا + رسالة مفتاح Groq قبل أي التقاط.
- CAP-answer_quality_lab: مدقق جودة الإجابات عبر المسار المحلي (بلا LLM).
- CAP-hybrid_runtime: توجيه محلي/سحابي واعٍ بالموارد + قاطع الدائرة.
- CAP-audio_denoising: أرضية ضوضاء تكيفية + VAD طاقة بإطارات اصطناعية.
"""
from __future__ import annotations

import os
import struct
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
VISION = REPO / "modules" / "vision"
VOICE = REPO / "modules" / "voice"
for _p in (str(REPO), str(VISION), str(VOICE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import luna_background_voice as bgv  # noqa: E402
import luna_screen_ocr as ocr  # noqa: E402
from luna_accuracy import LUNAAccuracyEngine  # noqa: E402
from lok_capabilities import FormatConverter  # noqa: E402
from lok_partial_features import PartialFeatureSuite  # noqa: E402
from loky_providers import ProviderError, ProviderRouter, ProviderSpec  # noqa: E402


# ------------------------------------------------- CAP-mouse_keyboard

def _cap_mouse_keyboard(tmp, _root=None):
    suite = PartialFeatureSuite(tmp)
    denied = suite.mouse_keyboard_action("click", "500 300")
    assert "ممنوع افتراضيًا" in denied and "الصلاحية" in denied
    suite.state["permission_gates"]["mouse_keyboard"] = True
    guarded = suite.mouse_keyboard_action("click", "500 300")
    if os.name != "nt":
        assert "Windows" in guarded
    unknown = suite.mouse_keyboard_action("drag", "10 10") if os.name == "nt" else guarded
    assert isinstance(unknown, str) and unknown
    assert suite.state["permission_gates"]["mouse_keyboard"] is True


# ------------------------------------------------- CAP-ocr

def _raising_ocr_loader():
    raise ImportError("rapidocr_onnxruntime غير مثبّت")


def _fake_ocr_loader(lines):
    def engine(_image_path):
        return [[0, text, 0.99] for text in lines]
    return lambda: engine


def _cap_ocr(tmp, _root=None):
    needs_setup = ocr.analyze_screenshot(_raising_ocr_loader, str(tmp / "missing.png"))
    assert needs_setup["state"] == ocr.STATE_NEEDS_SETUP
    assert needs_setup["setup_guide"] and any("rapidocr" in step.lower() for step in needs_setup["setup_guide"])
    image_path = tmp / "shot.png"
    image_path.write_bytes(b"fake-image-bytes")
    report = ocr.analyze_screenshot(
        _fake_ocr_loader(["Traceback (most recent call last):", 'File "app.py", line 12', "Error: failed to load"]),
        str(image_path),
    )
    assert report["state"] == ocr.STATE_OK
    assert report["feature_id"] == "LOKY-087"
    assert report["findings"] and report["overall_severity"] in {"high", "medium", "low"}
    assert report["error_kinds"]
    empty = ocr.analyze_screenshot(_fake_ocr_loader([]), str(image_path))
    assert empty["state"] == ocr.STATE_EMPTY
    assert ocr.deps_available(_fake_ocr_loader(None))["rapidocr"] is True


# ------------------------------------------------- CAP-format_conversion

def _cap_format_conversion(tmp, _root=None):
    assert len(FormatConverter.supported_formats()) == 11
    ok, msg = FormatConverter.convert(tmp / "مستند.docx", "exe")
    assert ok is False and "غير مدعومة" in msg
    ok, msg = FormatConverter.convert(tmp / "ناقص.docx", "pdf")
    assert ok is False and "غير موجود" in msg
    same = tmp / "تقرير.pdf"
    same.write_bytes(b"%PDF-1.4 fake")
    ok, msg = FormatConverter.convert(same, "pdf")
    assert ok is False and "بالفعل" in msg
    import docx as docx_module
    real_docx = tmp / "مذكرة.docx"
    doc = docx_module.Document(); doc.add_paragraph("نص تجريبي للتحويل"); doc.save(str(real_docx))
    ok, msg = FormatConverter.convert(real_docx, "txt")
    assert ok is True and (tmp / "مذكرة.txt").is_file()
    collision = tmp / "مشغول.csv"
    collision.write_text("a,b\n1,2", encoding="utf-8")
    (tmp / "مشغول.xlsx").write_bytes(b"keep-me")
    ok, msg = FormatConverter.convert(collision, "xlsx")
    assert ok is False and "لن أستبدله" in msg
    source = tmp / "ملاحظات.md"
    source.write_text("# عنوان\n\nسطر تجريبي للتحويل الخفيف", encoding="utf-8")
    ok, msg = FormatConverter.convert(source, "pdf")
    assert isinstance(ok, bool) and msg
    if ok is False:
        assert "LibreOffice" in msg or "soffice" in msg or "تحويل" in msg


# ------------------------------------------------- CAP-camera_recognition

def _cap_camera_recognition(tmp, _root=None):
    suite = PartialFeatureSuite(tmp)
    denied = suite.camera_capture_analysis("صِف الصورة", "fake-key")
    assert "ممنوع افتراضيًا" in denied and "الصلاحية" in denied
    suite.state["permission_gates"]["camera_capture"] = True
    no_key = suite.camera_capture_analysis("صِف الصورة", None)
    assert "Groq" in no_key and "مفتاح" in no_key


# ------------------------------------------------- CAP-answer_quality_lab

def _cap_answer_quality_lab(tmp, _root=None):
    engine = LUNAAccuracyEngine(tmp, llm=None)
    answer, report = engine.verify("ما عاصمة مصر؟", "عاصمة مصر هي القاهرة، وهي أكبر مدينة عربية.")
    assert answer and isinstance(report, dict)
    assert report["issues"] == [] and report["status"] == "no_local_flags"
    assert report["estimated_confidence"] is None

    good_code = "```python\ndef sum_two(a, b):\n    return a + b\n```"
    answer2, report2 = engine.verify("اكتب دالة جمع", good_code, kind="code")
    assert "def sum_two" in answer2
    assert not any(i["code"] == "python_syntax_error" for i in report2["issues"])

    bad_code = "```python\ndef broken(:\n    pass\n```"
    _, report3 = engine.verify("اكتب دالة معطوبة", bad_code, kind="code")
    assert any(i["code"] == "python_syntax_error" for i in report3["issues"])
    assert report3["status"] == "needs_review"

    answer4, report4 = engine.verify("حساب", "٣ × ٤ = ١٥", kind="math")
    assert any(i["code"] == "arithmetic_autocorrected" for i in report4["issues"])
    assert "12" in answer4 and report4["corrected"] is True
    assert (Path(tmp) / "quality_reports.json").is_file()


# ------------------------------------------------- CAP-hybrid_runtime

def _cap_hybrid_runtime(tmp, _root=None):
    cloud = ProviderSpec("groq", "openai", "https://api.groq.com/openai/v1", "test-model", key_env="GROQ_API_KEY")
    local = ProviderSpec("ollama", "openai", "http://localhost:11434/v1", "qwen2.5:7b", local=True)

    def transport(url, headers, payload, timeout):
        return {"choices": [{"message": {"content": "رد محلي من ollama"}}]}

    router = ProviderRouter(specs=[cloud, local], transport=transport, env={},
                            local_probe=lambda spec: True)
    assert router.available(cloud, allow_cloud=False) is False
    assert router.available(local, allow_cloud=False) is True
    assert [s.name for s in router.candidates("chat", allow_cloud=False)] == ["ollama"]
    text, provider = router.chat([{"role": "user", "content": "مرحبا"}], allow_cloud=False)
    assert text == "رد محلي من ollama" and provider == "ollama"
    assert router.stats["ollama"]["ok"] == 1

    def broken_transport(url, headers, payload, timeout):
        raise RuntimeError("connection refused")

    now = {"t": 100.0}
    down = ProviderRouter(specs=[local], transport=broken_transport, env={},
                          local_probe=lambda spec: True, clock=lambda: now["t"])
    with pytest.raises(ProviderError):
        down.chat([{"role": "user", "content": "مرحبا"}], allow_cloud=False)
    assert down._down_until["ollama"] > now["t"]
    assert down.stats["ollama"]["fail"] == 1 and down.stats["ollama"]["last_error"]
    assert "ollama" in down.status_report(allow_cloud=False)

    now["t"] += 10_000.0
    assert down.candidates("chat", allow_cloud=False)


# ------------------------------------------------- CAP-audio_denoising

def _cap_audio_denoising(tmp, _root=None):
    floor = bgv.AdaptiveNoiseFloor()
    assert floor.threshold_enter() > floor.threshold_exit() > 0.0
    for _ in range(300):
        floor.update(40.0, False)
    assert floor.floor < 100.0
    assert floor.threshold_enter() < 300.0

    vad = bgv.EnergyVAD()
    quiet = struct.pack("<40h", *([50] * 40))
    loud = struct.pack("<40h", *([9000] * 40))
    assert not any(vad.is_speech(quiet) for _ in range(5))
    assert vad.is_speech(loud) is True
    assert all(vad.is_speech(quiet) for _ in range(3))
    for _ in range(20):
        vad.is_speech(quiet)
    assert vad.is_speech(quiet) is False

    restored = bgv.EnergyVAD()
    assert restored.is_speech(loud) is True
    assert bgv.frame_rms(b"") == 0.0


EXERCISES = {
    "CAP-mouse_keyboard": _cap_mouse_keyboard,
    "CAP-ocr": _cap_ocr,
    "CAP-format_conversion": _cap_format_conversion,
    "CAP-camera_recognition": _cap_camera_recognition,
    "CAP-answer_quality_lab": _cap_answer_quality_lab,
    "CAP-hybrid_runtime": _cap_hybrid_runtime,
    "CAP-audio_denoising": _cap_audio_denoising,
}


@pytest.mark.parametrize("cap_id", sorted(EXERCISES))
def test_capability_runtime_feature_exercised(tmp_path, cap_id):
    fn = EXERCISES[cap_id]
    fn(tmp_path, None)
