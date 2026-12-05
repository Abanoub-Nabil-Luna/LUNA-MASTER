from __future__ import annotations

import json
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

import loky_speech as speech


def _fake_torch(cuda_available=False):
    module = ModuleType("torch")
    module.cuda = SimpleNamespace(is_available=lambda: cuda_available)
    return module


def test_qwencleo_requires_a_local_model_directory(monkeypatch):
    speech._QWENCLEO = None
    monkeypatch.delenv("LOKY_QWENCLEO_MODEL_PATH", raising=False)
    monkeypatch.setenv("LOKY_QWENCLEO_MODEL_ID", "mohammedaly22/QwenCleo-ASR")
    with pytest.raises(RuntimeError, match="لن يتم تنزيل أي موديل تلقائيًا"):
        speech.get_qwencleo()


def test_qwencleo_passes_only_the_existing_local_model_path(monkeypatch, tmp_path):
    speech._QWENCLEO = None
    model_path = tmp_path / "qwencleo"
    model_path.mkdir()
    captured = {}

    class FakeQwenCleo:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    qwen_module = ModuleType("qwencleo_asr")
    qwen_module.QwenCleoASR = FakeQwenCleo
    monkeypatch.setitem(sys.modules, "torch", _fake_torch(False))
    monkeypatch.setitem(sys.modules, "qwencleo_asr", qwen_module)
    monkeypatch.setattr(speech, "_vendor_source", lambda _relative: tmp_path)
    monkeypatch.setenv("LOKY_QWENCLEO_MODEL_PATH", str(model_path))
    monkeypatch.setenv("LOKY_QWENCLEO_DEVICE", "cpu")
    monkeypatch.setenv("LOKY_QWENCLEO_DTYPE", "float32")

    try:
        assert isinstance(speech.get_qwencleo(), FakeQwenCleo)
        assert captured["model_id"] == str(model_path.resolve())
        assert captured["device"] == "cpu"
        assert captured["dtype"] == "float32"
    finally:
        speech._QWENCLEO = None


def test_voice_tut_requires_a_local_model_directory(monkeypatch, tmp_path):
    speech._VOICETUT = None
    monkeypatch.delenv("LOKY_VOICETUT_MODEL_PATH", raising=False)
    monkeypatch.setenv("LOKY_VOICETUT_MODEL_ID", "mohammedaly22/VoiceTut-TTS")
    with pytest.raises(RuntimeError, match="لن يتم تنزيل أي موديل تلقائيًا"):
        speech.synthesize_voicetut("ازيك عامل ايه", str(tmp_path / "out.wav"))


def test_voice_tut_loads_only_local_checkpoint_and_generates_wav(monkeypatch, tmp_path):
    speech._VOICETUT = None
    model_path = tmp_path / "voicetut"
    reference_dir = model_path / "reference_speakers"
    reference_dir.mkdir(parents=True)
    references = reference_dir / "references.json"
    references.write_text("[]", encoding="utf-8")
    captured = {}

    class FakeVoiceTut:
        @classmethod
        def from_pretrained(cls, model, **kwargs):
            captured.update(model=model, **kwargs)
            return cls()

        def synthesize(self, text, **kwargs):
            captured["text"] = text
            captured["synthesis"] = kwargs
            Path(kwargs["output"]).write_bytes(b"RIFF" + b"x" * 2048)

    voice_module = ModuleType("voicetut_tts")
    voice_module.VoiceTutTTS = FakeVoiceTut
    monkeypatch.setitem(sys.modules, "torch", _fake_torch(False))
    monkeypatch.setitem(sys.modules, "voicetut_tts", voice_module)
    monkeypatch.setattr(speech, "_vendor_source", lambda _relative: tmp_path)
    monkeypatch.setenv("LOKY_VOICETUT_MODEL_PATH", str(model_path))
    monkeypatch.setenv("LOKY_VOICETUT_DEVICE", "cpu")
    monkeypatch.setenv("LOKY_VOICETUT_DTYPE", "float32")

    output = tmp_path / "out.wav"
    try:
        result = speech.synthesize_voicetut(
            "ازيك عامل ايه", str(output), speaker="Shaker", rate="-5%"
        )
        assert result == str(output)
        assert output.is_file() and output.stat().st_size > 1024
        assert captured["model"] == str(model_path.resolve())
        assert captured["references"] == str(references)
        assert captured["synthesis"]["speaker"] == "Shaker"
    finally:
        speech._VOICETUT = None


def test_explicit_qwencleo_backend_routes_away_from_whisper(monkeypatch):
    monkeypatch.setenv("LOKY_ASR_BACKEND", "qwencleo")
    monkeypatch.setattr(speech, "transcribe_qwencleo", lambda samples: "نص QwenCleo")
    monkeypatch.setattr(speech, "get_whisper", lambda: pytest.fail("Whisper must not load"))
    monkeypatch.setattr(speech, "reduce_background_noise", lambda samples: samples)
    monkeypatch.setattr(speech, "boost_level", lambda samples: samples)

    assert speech.transcribe([0.1] * 8_000) == "نص QwenCleo"


def test_continuous_voice_warms_the_selected_recognizer():
    main = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "warm_up_asr()" in main
    assert "get_whisper()" not in main
