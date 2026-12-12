from __future__ import annotations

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


def _reset_qwen():
    speech._QWENCLEO_INSTANCE = None
    speech._QWENCLEO_MODEL_PATH = None


def _reset_voicetut():
    speech._VOICETUT_ENGINE = None
    speech._VOICETUT_ENGINE_KEY = None


def test_qwencleo_requires_an_explicit_local_checkpoint(monkeypatch):
    _reset_qwen()
    monkeypatch.delenv("LOKY_QWENCLEO_MODEL_PATH", raising=False)
    monkeypatch.setenv("LOKY_QWENCLEO_MODEL_ID", "mohammedaly22/QwenCleo-ASR")
    with pytest.raises(RuntimeError, match="لن يتم تنزيل أوزان تلقائيًا"):
        speech._get_qwencleo_asr()


def test_qwencleo_adapter_receives_only_the_local_checkpoint(monkeypatch, tmp_path):
    _reset_qwen()
    model_path = tmp_path / "qwencleo"
    model_path.mkdir()
    captured = {}

    class FakeQwenAdapter:
        def __init__(self, path, *, device):
            captured.update(path=path, device=device)

        def _load_engine(self):
            captured["loaded"] = True

    qwen_module = ModuleType("loky_qwencleo")
    qwen_module.QwenCleoLocalASR = FakeQwenAdapter
    monkeypatch.setitem(sys.modules, "loky_qwencleo", qwen_module)
    monkeypatch.setenv("LOKY_QWENCLEO_MODEL_PATH", str(model_path))
    monkeypatch.setenv("LOKY_QWENCLEO_DEVICE", "cpu")

    try:
        adapter = speech._get_qwencleo_asr()
        assert isinstance(adapter, FakeQwenAdapter)
        assert captured["path"] == model_path.resolve()
        assert captured["device"] == "cpu"
        assert speech.warm_up_asr() == "qwencleo"
        assert captured["loaded"] is True
    finally:
        _reset_qwen()


def test_transcribe_routes_explicit_qwencleo_backend_without_whisper(monkeypatch):
    monkeypatch.setenv("LOKY_ASR_BACKEND", "qwencleo")
    monkeypatch.setenv("LOKY_ASR_PROVIDER", "auto")
    monkeypatch.setattr(speech, "_transcribe_qwencleo", lambda samples, language="ar": "نص QwenCleo")
    monkeypatch.setattr(speech, "get_whisper", lambda: pytest.fail("Whisper must not be selected"))
    assert speech.transcribe([0.1] * 8_000) == "نص QwenCleo"


def test_voice_tut_requires_a_local_checkpoint_and_speaker_manifest(monkeypatch, tmp_path):
    _reset_voicetut()
    monkeypatch.delenv("LOKY_VOICETUT_MODEL_PATH", raising=False)
    monkeypatch.setenv("LOKY_VOICETUT_MODEL_ID", "mohammedaly22/VoiceTut-TTS")
    with pytest.raises(RuntimeError, match="لن يتم تنزيل موديل تلقائيًا"):
        speech.synthesize_voicetut("ازيك عامل ايه", str(tmp_path / "out.wav"))

    model_path = tmp_path / "voicetut"
    model_path.mkdir()
    monkeypatch.setenv("LOKY_VOICETUT_MODEL_PATH", str(model_path))
    with pytest.raises(RuntimeError, match="references.json"):
        speech.synthesize_voicetut("ازيك عامل ايه", str(tmp_path / "out.wav"))
    _reset_voicetut()


def test_voice_tut_loads_local_checkpoint_and_generates_wav(monkeypatch, tmp_path):
    _reset_voicetut()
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
    monkeypatch.setenv("LOKY_VOICETUT_MODEL_PATH", str(model_path))
    monkeypatch.setenv("LOKY_VOICETUT_DEVICE", "cpu")
    monkeypatch.setenv("LOKY_VOICETUT_DTYPE", "float32")

    output = tmp_path / "out.wav"
    try:
        result = speech.synthesize_voicetut(
            "  ازيك  يا   لونا  ", str(output), speaker="Shaker", rate="-5%"
        )
        assert result == str(output.resolve())
        assert output.is_file() and output.stat().st_size > 44
        assert captured["model"] == str(model_path.resolve())
        assert captured["references"] == str(references)
        assert captured["language"] == "ar"
        assert captured["synthesis"]["speaker"] == "Shaker"
        assert captured["synthesis"]["speed"] == 0.95
    finally:
        _reset_voicetut()


def test_realtimestt_requires_an_existing_local_model(monkeypatch, tmp_path):
    monkeypatch.delenv("LOKY_REALTIME_STT_MODEL_PATH", raising=False)
    with pytest.raises(RuntimeError, match="LOKY_REALTIME_STT_MODEL_PATH"):
        speech.create_realtimestt_recorder()

    model_path = tmp_path / "whisper-small"
    model_path.mkdir()
    monkeypatch.setenv("LOKY_REALTIME_STT_MODEL_PATH", str(model_path))
    captured = {}

    class FakeRecorder:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    module = ModuleType("RealtimeSTT")
    module.AudioToTextRecorder = FakeRecorder
    monkeypatch.setitem(sys.modules, "RealtimeSTT", module)
    recorder = speech.create_realtimestt_recorder()
    assert isinstance(recorder, FakeRecorder)
    assert captured["model"] == str(model_path.resolve())
    assert captured["download_root"] == str(tmp_path.resolve())
    assert captured["language"] == "ar"
    assert captured["use_microphone"] is True


def test_continuous_voice_warms_the_selected_recognizer():
    main = (ROOT / "main.py").read_text(encoding="utf-8")
    WORKERS_SRC = (Path(__file__).resolve().parents[1] / 'modules' / 'workers' / 'background.py').read_text(encoding='utf-8')
    assert "warm_up_asr()" in WORKERS_SRC
    assert "get_whisper()" not in main
