# -*- coding: utf-8 -*-
"""تغطية الرؤية الحاسوبية (النظام 27): عامل تحليل المرفقات المرئية VisionAttachmentWorker.

يغطي حدود الأحجام والصيغ، تجهيز الصور والفيديو، بناء رسائل النموذج، ومسار التشغيل
run() مع مزود نموذج مزيّف — بلا شبكة ولا واجهة حقيقية.
"""
from __future__ import annotations

import base64
import io
import sys
import types
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "modules"))


def _ensure_complete_qt():
    """ضمان توفر ما يستورده background فعليًا من Qt قبل استيراده.

    نفس ضمانة tests/test_workers_extraction.py: عند غياب PySide6 نستكمل
    stubًا كاملًا بدل stub ناقص قد يزرعه اختبار آخر في sys.modules.
    """
    try:
        from PySide6.QtCore import Qt, QThread, QTimer, Signal  # noqa: F401
        from PySide6.QtWidgets import QDialog, QLabel, QVBoxLayout  # noqa: F401
        return
    except Exception:
        pass

    class _Signal:
        def __init__(self, *args, **kwargs):
            self.name = None

        def __set_name__(self, owner, name):
            self.name = name

    class QThread:
        def __init__(self, *args, **kwargs):
            self._interrupted = False

        def isInterruptionRequested(self):
            return self._interrupted

        def requestInterruption(self):
            self._interrupted = True

    _qt_core = sys.modules.get("PySide6.QtCore") or types.ModuleType("PySide6.QtCore")
    for _name, _val in (
        ("QThread", QThread), ("Signal", _Signal),
        ("QEvent", type("QEvent", (), {})),
        ("QObject", type("QObject", (), {"__init__": lambda self, *a, **k: None})),
        ("Slot", lambda *a, **k: (lambda fn: fn)),
        ("QTimer", type("QTimer", (), {})),
        ("Qt", types.SimpleNamespace()),
    ):
        if not hasattr(_qt_core, _name):
            setattr(_qt_core, _name, _val)
    _qt_widgets = types.ModuleType("PySide6.QtWidgets")
    _qt_widgets.QDialog = type("QDialog", (), {})
    _qt_widgets.QLabel = type("QLabel", (), {})
    _qt_widgets.QVBoxLayout = type("QVBoxLayout", (), {})
    _pyside = types.ModuleType("PySide6")
    _pyside.QtCore = _qt_core
    _pyside.QtWidgets = _qt_widgets
    sys.modules["PySide6"] = _pyside
    sys.modules["PySide6.QtCore"] = _qt_core
    sys.modules["PySide6.QtWidgets"] = _qt_widgets


_ensure_complete_qt()

from modules.workers import background  # noqa: E402

TINY_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/pWQAAAAASUVORK5CYII="
)


class _Recorder:
    """يلتقط ما يُبث في result_ready دون قائمة أحداث Qt حقيقية."""

    def __init__(self):
        self.emitted = []

    def emit(self, *args):
        self.emitted.append(args[0] if args else None)


@pytest.fixture(autouse=True)
def _bound_services():
    """الربط المتأخر عقد صارم؛ نربط دمى للاختبار قبل أي استدعاء للعمال."""
    background.bind(**{name: object() for name in background.REQUIRED})
    yield


def _jpeg_bytes(size=(12, 9)):
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", size, (120, 30, 200)).save(buf, format="JPEG")
    return buf.getvalue()


# ---------------- حدود الترميز (_encode_image) ----------------

def test_encode_image_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError) as ei:
        background.VisionAttachmentWorker._encode_image(tmp_path / "لا_يوجد.png")
    assert "لا_يوجد" in str(ei.value)


def test_encode_image_empty_file(tmp_path):
    p = tmp_path / "فارغ.png"
    p.write_bytes(b"")
    with pytest.raises(ValueError, match="فارغ"):
        background.VisionAttachmentWorker._encode_image(p)


def test_encode_image_oversized_source(tmp_path, monkeypatch):
    monkeypatch.setattr(background.VisionAttachmentWorker, "MAX_SOURCE_BYTES", 16)
    p = tmp_path / "كبير.png"
    p.write_bytes(TINY_PNG)  # 70 بايت > 16
    with pytest.raises(ValueError, match="يتجاوز الحد"):
        background.VisionAttachmentWorker._encode_image(p)


def test_encode_image_png_passthrough_keeps_original_bytes(tmp_path):
    p = tmp_path / "صورة.png"
    p.write_bytes(TINY_PNG)
    out = background.VisionAttachmentWorker._encode_image(p)
    assert out["mime"] == "image/png"
    assert base64.b64decode(out["data"]) == TINY_PNG


def test_encode_image_jpeg_passthrough(tmp_path):
    raw = _jpeg_bytes()
    p = tmp_path / "صورة.jpg"
    p.write_bytes(raw)
    out = background.VisionAttachmentWorker._encode_image(p)
    assert out["mime"] == "image/jpeg"
    assert base64.b64decode(out["data"]) == raw


def test_encode_image_unsupported_type_without_pillow(tmp_path, monkeypatch):
    # إيقاف استيراد Pillow كليًا: ملف بلا mime مدعوم يفشل برسالة واضحة.
    monkeypatch.setitem(sys.modules, "PIL", None)
    p = tmp_path / "مستند.xyz"
    p.write_bytes(b"not-an-image")
    with pytest.raises(RuntimeError, match="Pillow"):
        background.VisionAttachmentWorker._encode_image(p)


def test_encode_image_corrupt_bmp_reports_cleanly(tmp_path):
    pytest.importorskip("PIL")
    p = tmp_path / "تالف.bmp"  # image/bmp ليس من الصيغ الممررة مباشرة
    p.write_bytes(b"not-an-image")
    with pytest.raises(ValueError, match="تعذر تجهيز"):
        background.VisionAttachmentWorker._encode_image(p)


def test_encode_image_compression_floor(tmp_path, monkeypatch):
    pytest.importorskip("PIL")
    monkeypatch.setattr(background.VisionAttachmentWorker, "MAX_IMAGE_BYTES", 1)
    p = tmp_path / "صغيرة.jpg"
    p.write_bytes(_jpeg_bytes())
    with pytest.raises(ValueError, match="تعذر ضغط"):
        background.VisionAttachmentWorker._encode_image(p)


# ---------------- تجهيز الوسائط (prepare_media / _prepare_video) ----------------

def test_supported_media_tables():
    cls = background.VisionAttachmentWorker
    assert cls.MAX_IMAGE_BYTES == 4 * 1024 * 1024
    assert cls.MAX_VIDEO_FRAMES == 3
    assert {"image/jpeg", "image/png", "image/webp"} <= cls.SUPPORTED_IMAGE_MIMES
    for ext in (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".gif"):
        assert ext in cls.IMAGE_EXTENSIONS
    for ext in (".mp4", ".mkv", ".mov", ".avi", ".webm"):
        assert ext in cls.VIDEO_EXTENSIONS


def test_prepare_media_rejects_unsupported_extension(tmp_path):
    p = tmp_path / "نص.txt"
    p.write_text("مرحبا", encoding="utf-8")
    with pytest.raises(ValueError, match="صيغة الرؤية غير مدعومة"):
        background.VisionAttachmentWorker.prepare_media(p)


def test_prepare_media_missing_video(tmp_path):
    with pytest.raises(FileNotFoundError):
        background.VisionAttachmentWorker.prepare_media(tmp_path / "مقطع.mp4")


def test_prepare_media_video_requires_ffmpeg(tmp_path, monkeypatch):
    p = tmp_path / "مقطع.mp4"
    p.write_bytes(b"raw")
    monkeypatch.setattr(background.shutil, "which", lambda name: None)
    with pytest.raises(RuntimeError, match="FFmpeg"):
        background.VisionAttachmentWorker.prepare_media(p)


class _Proc:
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def _fake_media_tools(monkeypatch, probe_stdout="10.0\n", probe_returncode=0, frame_bytes=None):
    calls = []

    def fake_run(cmd, capture_output=False, text=False, timeout=None, shell=False, **kwargs):
        calls.append(list(cmd))
        if "ffprobe" in Path(str(cmd[0])).name:
            return _Proc(probe_returncode, stdout=probe_stdout)
        if frame_bytes is not None:
            Path(cmd[-1]).write_bytes(frame_bytes)
        return _Proc(0)

    monkeypatch.setattr(background.shutil, "which", lambda name: "/usr/bin/" + name)
    monkeypatch.setattr(background.subprocess, "run", fake_run)
    return calls


def test_prepare_video_extracts_three_frames(tmp_path, monkeypatch):
    pytest.importorskip("PIL")
    video = tmp_path / "مقطع.mkv"
    video.write_bytes(b"raw")
    frame_bytes = _jpeg_bytes((8, 8))
    calls = _fake_media_tools(monkeypatch, frame_bytes=frame_bytes)

    frames = background.VisionAttachmentWorker._prepare_video(video)
    assert len(frames) == background.VisionAttachmentWorker.MAX_VIDEO_FRAMES == 3
    assert all(f["mime"] == "image/jpeg" for f in frames)
    assert frames[0]["data"] == base64.b64encode(frame_bytes).decode("ascii")
    stamps = [c[c.index("-ss") + 1] for c in calls if "-ss" in c]
    assert stamps == ["1.0", "5.0", "9.0"]


def test_prepare_video_rejects_invalid_duration(tmp_path, monkeypatch):
    video = tmp_path / "مقطع.mp4"
    video.write_bytes(b"raw")
    calls = _fake_media_tools(monkeypatch)
    for probe_out in ("abc", "0", "-3", "nan", "inf", ""):
        calls.clear()
        monkeypatch.setattr(_Proc, "stdout", probe_out, raising=False)
        with pytest.raises(ValueError):
            background.VisionAttachmentWorker._prepare_video(video)
    assert calls  # تم استدعاء ffprobe فعلاً قبل الرفض


def test_prepare_video_reports_probe_failure(tmp_path, monkeypatch):
    video = tmp_path / "مقطع.mp4"
    video.write_bytes(b"raw")
    _fake_media_tools(monkeypatch, probe_returncode=1)
    with pytest.raises(ValueError, match="تعذر قراءة مدة الفيديو"):
        background.VisionAttachmentWorker._prepare_video(video)


# ---------------- بناء رسائل النموذج (build_messages) ----------------

def test_build_messages_without_system_prompt(tmp_path):
    p = tmp_path / "صورة.png"
    p.write_bytes(TINY_PNG)
    worker = background.VisionAttachmentWorker([str(p)], "ما هذا؟")
    messages = worker.build_messages(p)
    assert len(messages) == 1
    assert messages[0]["role"] == "user"
    assert "ما هذا؟" in messages[0]["content"]
    assert "صورة.png" in messages[0]["content"]


def test_build_messages_truncates_system_prompt(tmp_path):
    p = tmp_path / "صورة.png"
    p.write_bytes(TINY_PNG)
    worker = background.VisionAttachmentWorker([str(p)], "سؤال", system_prompt="ن" * 7000)
    messages = worker.build_messages(p)
    assert messages[0]["role"] == "system"
    assert messages[0]["content"] == "ن" * 6000


def test_build_messages_video_disclosure_note(tmp_path, monkeypatch):
    p = tmp_path / "مقطع.mp4"
    p.write_bytes(b"raw")
    monkeypatch.setattr(
        background.VisionAttachmentWorker,
        "_prepare_video",
        classmethod(lambda cls, source: [{"mime": "image/jpeg", "data": "ZmFrZQ=="}]),
    )
    worker = background.VisionAttachmentWorker([str(p)], "لخص")
    messages = worker.build_messages(p)
    user_content = messages[-1]["content"]
    assert "فيديو" in user_content
    assert "لا يشمل الصوت" in user_content


# ---------------- مسار التشغيل (run) ----------------

def test_run_emits_descriptions_for_each_image(tmp_path, monkeypatch):
    p1 = tmp_path / "واحد.png"
    p1.write_bytes(TINY_PNG)
    p2 = tmp_path / "اثنان.png"
    p2.write_bytes(TINY_PNG)
    calls = []

    def fake_complete(messages, **kwargs):
        calls.append((messages, kwargs))
        return {"text": "وصف الصورة"}

    monkeypatch.setattr(background, "_luna_model_complete_with_info", fake_complete)
    worker = background.VisionAttachmentWorker([str(p1), str(p2)], "اشرح")
    worker.result_ready = _Recorder()
    worker.run()
    text = worker.result_ready.emitted[0]
    assert "واحد.png" in text and "اثنان.png" in text
    assert "وصف الصورة" in text
    assert len(calls) == 2
    for _, kwargs in calls:
        assert kwargs["purpose"] == "chat"
        assert kwargs["temperature"] == 0.2
        assert kwargs["max_tokens"] == 1200


def test_run_falls_back_when_model_returns_empty_text(tmp_path, monkeypatch):
    p = tmp_path / "صورة.png"
    p.write_bytes(TINY_PNG)
    monkeypatch.setattr(background, "_luna_model_complete_with_info", lambda *a, **k: {"text": "   "})
    worker = background.VisionAttachmentWorker([str(p)], "سؤال")
    worker.result_ready = _Recorder()
    worker.run()
    assert "لم يرجع نموذج الرؤية وصفًا" in worker.result_ready.emitted[0]
    assert "صورة.png" in worker.result_ready.emitted[0]


def test_run_reports_model_errors_per_file(tmp_path, monkeypatch):
    p = tmp_path / "صورة.png"
    p.write_bytes(TINY_PNG)

    def boom(*a, **k):
        raise RuntimeError("انقطاع مزود")

    monkeypatch.setattr(background, "_luna_model_complete_with_info", boom)
    worker = background.VisionAttachmentWorker([str(p)], "سؤال")
    worker.result_ready = _Recorder()
    worker.run()
    text = worker.result_ready.emitted[0]
    assert "صورة.png" in text
    assert "RuntimeError" in text and "انقطاع مزود" in text


def test_run_without_paths_emits_fallback():
    worker = background.VisionAttachmentWorker([], "سؤال")
    worker.result_ready = _Recorder()
    worker.run()
    assert worker.result_ready.emitted == ["لم أجد ملفًا مرئيًا صالحًا للتحليل."]


def test_run_stops_when_interruption_requested(tmp_path, monkeypatch):
    p = tmp_path / "صورة.png"
    p.write_bytes(TINY_PNG)

    def fail(*a, **k):
        raise AssertionError("لا يجب استدعاء النموذج بعد طلب الإيقاف")

    monkeypatch.setattr(background, "_luna_model_complete_with_info", fail)
    worker = background.VisionAttachmentWorker([str(p)], "سؤال")
    if hasattr(worker, "requestInterruption"):
        worker.requestInterruption()
    else:  # stub QThread بلا requestInterruption
        worker._interrupted = True
    worker.result_ready = _Recorder()
    worker.run()
    assert worker.result_ready.emitted == []
