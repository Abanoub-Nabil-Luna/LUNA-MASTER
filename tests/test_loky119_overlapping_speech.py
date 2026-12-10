# -*- coding: utf-8 -*-
"""اختبارات LOKY-119 — فهم الكلام المتداخل (بلا شبكة ولا حزم ثقيلة).

الفحوص الحاكمة:
- الصدق: بلا اعتماديات = unavailable_needs_setup مع دليل الإعداد، لا نتائج وهمية.
- الملفات: ملف مفقود و WAV تالف يعيدان حالات خطأ صريحة.
- منطق التداخل: حساب نطاقات التداخل بين متحدثين مختلفين صحيح رياضيًا.
- الحقن: محاكاة pyannote و whisperX عبر loaders مضبوطة — بدون تثبيت الحزم.
"""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
VOICE = REPO / "modules" / "voice"
for p in (str(REPO), str(VOICE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import loky_overlapping_speech as ols  # noqa: E402


def make_wav(tmp_path, name="clip.wav", seconds=1.0, rate=8000):
    path = tmp_path / name
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\x00\x00" * int(rate * seconds))
    return path


# ---------------------------------------------------------------- الهوية والصدق
def test_feature_identity():
    assert ols.FEATURE_ID == "LOKY-119"
    assert ols.FEATURE_NAME == "فهم الكلام المتداخل"
    assert "LOKY-119" in (ols.__doc__ or "")


def test_deps_report_is_boolean_dict():
    deps = ols.deps_available(lambda: None, lambda: None)
    assert deps == {"pyannote": False, "whisperx": False}
    deps2 = ols.deps_available(lambda: object, lambda: None)
    assert deps2["pyannote"] is True and deps2["whisperx"] is False


def test_analyze_missing_file_is_honest():
    out = ols.analyze("Z:/definitely/missing.wav", pyannote_loader=lambda: None)
    assert out["status"] == "error_missing_file"
    assert out["segments"] == [] and out["overlaps"] == []


def test_analyze_invalid_wav_is_honest(tmp_path):
    bad = tmp_path / "bad.wav"
    bad.write_text("هذا ليس ملف WAV", encoding="utf-8")
    out = ols.analyze(str(bad), pyannote_loader=lambda: None)
    assert out["status"] == "error_invalid_wav"


def test_analyze_without_deps_returns_setup_guide(tmp_path, monkeypatch):
    monkeypatch.setattr(ols, "_load_pyannote", lambda: None)
    monkeypatch.setattr(ols, "_load_whisperx", lambda: None)
    path = make_wav(tmp_path)
    out = ols.analyze(str(path))
    assert out["status"] == "unavailable_needs_setup"
    assert any("LOKY_PYANNOTE_MODEL" in step for step in out["setup"])
    assert out["segments"] == [] and out["overlaps"] == []
    assert out["wav"]["sample_rate"] == 8000


def test_inspect_wav_reports_real_values(tmp_path):
    path = make_wav(tmp_path, seconds=2.0, rate=16000)
    info = ols.inspect_wav(path)
    assert info["sample_rate"] == 16000 and info["duration_seconds"] == 2.0


# ---------------------------------------------------------------- منطق التداخل
def test_merge_overlap_detects_cross_speaker_overlap():
    segs = [
        {"speaker": "A", "start": 0.0, "end": 4.0},
        {"speaker": "B", "start": 2.0, "end": 6.0},
        {"speaker": "A", "start": 7.0, "end": 9.0},
    ]
    ov = ols.merge_overlap(segs)
    assert len(ov) == 1
    assert ov[0]["start"] == 2.0 and ov[0]["end"] == 4.0
    assert ov[0]["duration"] == 2.0


def test_merge_overlap_ignores_same_speaker_and_gaps():
    segs = [
        {"speaker": "A", "start": 0.0, "end": 4.0},
        {"speaker": "A", "start": 2.0, "end": 6.0},  # نفس المتحدث — ليس تداخلًا
        {"speaker": "B", "start": 8.0, "end": 9.0},  # بلا تقاطع
    ]
    assert ols.merge_overlap(segs) == []


def test_merge_overlap_merges_adjacent_spans():
    segs = [
        {"speaker": "A", "start": 0.0, "end": 5.0},
        {"speaker": "B", "start": 2.0, "end": 3.0},
        {"speaker": "C", "start": 3.0, "end": 4.5},
    ]
    ov = ols.merge_overlap(segs)
    assert len(ov) == 1 and ov[0]["start"] == 2.0 and ov[0]["end"] == 4.5


def test_summary_contains_numbers():
    segs = [{"speaker": "A", "start": 0, "end": 2}, {"speaker": "B", "start": 1, "end": 3}]
    ov = ols.merge_overlap(segs)
    s = ols.summarize(segs, ov)
    assert "2" in s and "تداخل" in s and "1" in s


# ---------------------------------------------------------------- الحقن (بلا تثبيت حزم)
class _FakeTurn:
    def __init__(self, start, end):
        self.start = start
        self.end = end


class _FakeAnnotation:
    def __init__(self, triples):
        self.triples = triples

    def itertracks(self, yield_label=False):
        for start, end, speaker in self.triples:
            yield _FakeTurn(start, end), None, speaker


class _FakePipeline:
    triples = []

    @staticmethod
    def from_pretrained(model):
        assert model, "يجب ضبط LOKY_PYANNOTE_MODEL"
        return lambda path: _FakeAnnotation(_FakePipeline.triples)


def test_analyze_with_injected_pyannote(tmp_path):
    _FakePipeline.triples = [(0.0, 4.0, "S0"), (2.0, 6.0, "S1")]
    path = make_wav(tmp_path)
    out = ols.analyze(
        str(path),
        pyannote_loader=lambda: _FakePipeline,
        whisperx_loader=lambda: None,
        env={"LOKY_PYANNOTE_MODEL": "local/model"},
    )
    assert out["status"] == "ok" and out["engine"] == "pyannote"
    assert len(out["segments"]) == 2
    assert out["overlaps"][0]["duration"] == 2.0
    assert "عدد المتحدثين" in out["summary"]


def test_analyze_whisperx_fallback_when_pyannote_fails(tmp_path):
    path = make_wav(tmp_path)

    class FakeWX:
        @staticmethod
        def load_model(name, device):
            assert device == "cpu"
            return FakeWX()

        @staticmethod
        def load_audio(p):
            return "audio"

        def transcribe(self, audio, language):
            assert language == "ar"
            return {"segments": [{"start": 1.0, "end": 2.5, "text": "مرحبا"}]}

    out = ols.analyze(
        str(path),
        pyannote_loader=lambda: None,
        whisperx_loader=lambda: FakeWX,
        env={"LOKY_WHISPER_LANGUAGE": "ar"},
    )
    assert out["status"] == "ok" and out["engine"] == "whisperx"
    assert out["segments"][0]["text"] == "مرحبا"
    assert out["overlaps"] == []


def test_pyannote_without_model_reports_setup_honestly(tmp_path, monkeypatch):
    monkeypatch.setattr(ols, "_load_whisperx", lambda: None)
    path = make_wav(tmp_path)

    out = ols.analyze(
        str(path),
        pyannote_loader=lambda: object,  # الحزمة موجودة لكن النموذج غير مضبوط
        env={},
    )
    assert out["status"] == "unavailable_needs_setup"
    assert any("pyannote" in e for e in out["errors"])
