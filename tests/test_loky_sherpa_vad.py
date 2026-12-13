from __future__ import annotations

import sys
import threading
from types import SimpleNamespace

import numpy as np
import pytest

from modules.core.core_voice import loky_sherpa_vad as sherpa_vad


class FakeVadConfig:
    def __init__(self):
        self.silero_vad = SimpleNamespace(
            model="",
            threshold=0.5,
            min_speech_duration=0.0,
            min_silence_duration=0.0,
            max_speech_duration=0.0,
        )


class FakeStream:
    def __init__(self, detector):
        self.detector = detector

    def accept_waveform(self, sample_rate, samples):
        assert sample_rate == 16000
        self.detector.ready = True


class FakeVadDetector:
    def __init__(self, config, buffer_size_in_seconds):
        self.config = config
        self.buffer_size_in_seconds = buffer_size_in_seconds
        self.queue = []
        self.ready = False
        self.accepted = []

    def create_stream(self):
        return FakeStream(self)

    def is_speech_detected(self, stream):
        return True

    def is_ready(self, stream):
        return self.ready

    def process(self, stream):
        self.ready = False
        self.queue.append(SimpleNamespace(samples=np.ones(8000, dtype=np.float32)))

    def empty(self, stream):
        return not self.queue

    def front_of(self, stream):
        return self.queue[0]

    def pop(self, stream):
        self.queue.pop(0)

    def flush(self, stream):
        return None


class FakeMic:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.read_count = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self, count):
        self.read_count += 1
        return np.zeros((count, 1), dtype=np.float32), False


def test_model_path_is_required_and_local_only(tmp_path, monkeypatch):
    monkeypatch.delenv("LOKY_SHERPA_VAD_MODEL_PATH", raising=False)
    with pytest.raises(sherpa_vad.SherpaVADSetupError, match="لن يتم تنزيل"):
        sherpa_vad.get_sherpa_vad()

    remote = "https://example.invalid/silero_vad.onnx"
    monkeypatch.setenv("LOKY_SHERPA_VAD_MODEL_PATH", remote)
    with pytest.raises(sherpa_vad.SherpaVADSetupError, match="غير موجود"):
        sherpa_vad.get_sherpa_vad()


def test_detector_is_configured_from_local_silero_model(tmp_path, monkeypatch):
    model = tmp_path / "silero_vad.onnx"
    model.write_bytes(b"fake-model")
    detector = FakeVadDetector
    monkeypatch.setenv("LOKY_SHERPA_VAD_MODEL_PATH", str(model))
    monkeypatch.setenv("LOKY_SHERPA_VAD_MIN_SILENCE_S", "0.9")
    monkeypatch.setenv("LOKY_SHERPA_VAD_THRESHOLD", "0.5")
    sherpa_vad.reset_cached_vad_for_tests()
    monkeypatch.setitem(sys.modules, "sherpa_onnx", SimpleNamespace(
        VadModelConfig=FakeVadConfig,
        VoiceActivityDetector=detector,
    ))
    try:
        result = sherpa_vad.get_sherpa_vad(max_speech_s=18)
        assert result.config.silero_vad.model == str(model.resolve())
        assert result.config.silero_vad.min_silence_duration == 0.9
        assert result.config.silero_vad.max_speech_duration == 18
        assert result.buffer_size_in_seconds >= 25
        assert sherpa_vad.get_sherpa_vad(max_speech_s=18) is result
    finally:
        sherpa_vad.reset_cached_vad_for_tests()


def test_capture_utterance_returns_completed_float32_segment(tmp_path, monkeypatch):
    model = tmp_path / "silero_vad.onnx"
    model.write_bytes(b"fake-model")
    monkeypatch.setenv("LOKY_SHERPA_VAD_MODEL_PATH", str(model))
    fake_detector = FakeVadDetector(FakeVadConfig(), buffer_size_in_seconds=30)

    def stream_factory(**kwargs):
        return FakeMic(**kwargs)

    # The detector emits one speech segment as soon as its first frame is processed.
    result = sherpa_vad.capture_utterance(
        threading.Event(),
        wait_start_s=3,
        max_s=10,
        detector=fake_detector,
        stream_factory=stream_factory,
    )
    assert result.dtype == np.float32
    assert result.shape == (8000,)


def test_capture_respects_stop_event_without_opening_microphone():
    stop = threading.Event()
    stop.set()

    def stream_factory(**kwargs):
        raise AssertionError("A pre-cancelled capture must not open the microphone.")

    result = sherpa_vad.capture_utterance(
        stop,
        detector=FakeVadDetector(FakeVadConfig(), buffer_size_in_seconds=30),
        stream_factory=stream_factory,
    )
    assert result is None


def test_missing_sherpa_package_is_reported_not_silently_fallback(tmp_path, monkeypatch):
    model = tmp_path / "silero_vad.onnx"
    model.write_bytes(b"fake-model")
    monkeypatch.setenv("LOKY_SHERPA_VAD_MODEL_PATH", str(model))
    sherpa_vad.reset_cached_vad_for_tests()
    monkeypatch.setitem(sys.modules, "sherpa_onnx", None)
    try:
        with pytest.raises(sherpa_vad.SherpaVADSetupError, match="غير مثبت"):
            sherpa_vad.get_sherpa_vad()
    finally:
        sherpa_vad.reset_cached_vad_for_tests()


def test_loky_speech_uses_sherpa_only_when_explicitly_selected(monkeypatch):
    from modules.core.core_voice import loky_speech

    calls = []
    fake_adapter = SimpleNamespace(
        capture_utterance=lambda *args, **kwargs: calls.append((args, kwargs)) or "captured"
    )
    monkeypatch.setitem(sys.modules, "modules.core.core_voice.loky_sherpa_vad", fake_adapter)
    monkeypatch.setenv("LOKY_VAD_BACKEND", "sherpa-silero")
    assert loky_speech.record_utterance(
        wait_start_s=4, max_s=12, end_silence_ms=600, device=2
    ) == "captured"
    assert calls == [((None,), {
        "wait_start_s": 4,
        "max_s": 12,
        "end_silence_ms": 600,
        "device": 2,
    })]

    stop_event = threading.Event()
    calls.clear()
    assert loky_speech.record_utterance(
        stop_event, wait_start_s=4, max_s=12, end_silence_ms=600, device=2
    ) == "captured"
    assert calls == [((stop_event,), {
        "wait_start_s": 4,
        "max_s": 12,
        "end_silence_ms": 600,
        "device": 2,
    })]


def test_loky_speech_rejects_unknown_vad_backend(monkeypatch):
    from modules.core.core_voice import loky_speech

    monkeypatch.setenv("LOKY_VAD_BACKEND", "download-whatever")
    with pytest.raises(RuntimeError, match="غير مدعومة"):
        loky_speech.record_utterance()


def test_warm_up_vad_keeps_energy_backend_as_default(monkeypatch):
    from modules.core.core_voice import loky_speech

    monkeypatch.delenv("LOKY_VAD_BACKEND", raising=False)
    assert loky_speech.warm_up_vad() == "energy"


def test_capture_uses_local_silence_setting_when_call_does_not_override(tmp_path, monkeypatch):
    model = tmp_path / "silero_vad.onnx"
    model.write_bytes(b"fake-model")
    monkeypatch.setenv("LOKY_SHERPA_VAD_MODEL_PATH", str(model))
    monkeypatch.setenv("LOKY_SHERPA_VAD_MIN_SILENCE_S", "0.7")
    fake_detector = FakeVadDetector(FakeVadConfig(), buffer_size_in_seconds=30)
    captured = {}

    def get_detector(**kwargs):
        captured.update(kwargs)
        return fake_detector

    monkeypatch.setattr(sherpa_vad, "get_sherpa_vad", get_detector)
    result = sherpa_vad.capture_utterance(
        threading.Event(),
        wait_start_s=3,
        max_s=10,
        stream_factory=lambda **kwargs: FakeMic(**kwargs),
    )
    assert result.shape == (8000,)
    assert captured == {"max_speech_s": 10, "min_silence_s": 0.7}


def test_capture_explicit_silence_argument_overrides_environment(tmp_path, monkeypatch):
    model = tmp_path / "silero_vad.onnx"
    model.write_bytes(b"fake-model")
    monkeypatch.setenv("LOKY_SHERPA_VAD_MODEL_PATH", str(model))
    monkeypatch.setenv("LOKY_SHERPA_VAD_MIN_SILENCE_S", "0.7")
    fake_detector = FakeVadDetector(FakeVadConfig(), buffer_size_in_seconds=30)
    captured = {}

    def get_detector(**kwargs):
        captured.update(kwargs)
        return fake_detector

    monkeypatch.setattr(sherpa_vad, "get_sherpa_vad", get_detector)
    result = sherpa_vad.capture_utterance(
        threading.Event(),
        wait_start_s=3,
        max_s=10,
        end_silence_ms=1200,
        stream_factory=lambda **kwargs: FakeMic(**kwargs),
    )
    assert result.shape == (8000,)
    assert captured == {"max_speech_s": 10, "min_silence_s": 1.2}
