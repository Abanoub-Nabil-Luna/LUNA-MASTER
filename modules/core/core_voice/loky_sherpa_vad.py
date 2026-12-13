# -*- coding: utf-8 -*-
"""Optional local Silero VAD integration for VEIO's existing microphone capture.

Uses sherpa-onnx's VoiceActivityDetector with a user-provisioned local ONNX
model. It does not download weights, create another microphone owner, persist
recordings, or change the default energy-based segmenter.
"""
from __future__ import annotations

import os
import threading
import time
from pathlib import Path
from typing import Any, Callable

SAMPLE_RATE = 16_000
READ_SAMPLES = 1_600  # 100 ms
MIN_RETURN_SAMPLES = 1_600
_MAX_BUFFER_SECONDS = 32.0

_VAD_LOCK = threading.RLock()
_VAD_INSTANCE: Any = None
_VAD_KEY: tuple | None = None


class SherpaVADSetupError(RuntimeError):
    """Setup error for the explicitly selected Sherpa Silero VAD backend."""


def _model_path() -> Path:
    configured = os.getenv("LOKY_SHERPA_VAD_MODEL_PATH", "").strip().strip('"')
    if not configured:
        raise SherpaVADSetupError(
            "Sherpa Silero VAD اختياري؛ حدد LOKY_SHERPA_VAD_MODEL_PATH "
            "إلى ملف silero_vad.onnx محلي. لن يتم تنزيل نموذج تلقائيًا."
        )
    path = Path(configured).expanduser().resolve()
    if not path.is_file() or path.suffix.casefold() != ".onnx":
        raise SherpaVADSetupError(
            "ملف LOKY_SHERPA_VAD_MODEL_PATH غير موجود أو ليس ملف ONNX صالحًا."
        )
    return path


def get_sherpa_vad(
    *,
    max_speech_s: float = 25.0,
    min_silence_s: float | None = None,
) -> Any:
    """Load/cache the VAD detector from an existing local model, never from a URL."""
    global _VAD_INSTANCE, _VAD_KEY
    model = _model_path()
    try:
        requested_silence = (
            float(os.getenv("LOKY_SHERPA_VAD_MIN_SILENCE_S", "0.9"))
            if min_silence_s is None else float(min_silence_s)
        )
        silence_s = max(0.2, min(2.5, requested_silence))
        threshold = max(
            0.05,
            min(0.99, float(os.getenv("LOKY_SHERPA_VAD_THRESHOLD", "0.5"))),
        )
        maximum = max(1.0, min(25.0, float(max_speech_s)))
    except (TypeError, ValueError):
        raise SherpaVADSetupError(
            "قيم Sherpa VAD الخاصة بالصمت والعتبة والمدة يجب أن تكون أرقامًا صالحة."
        ) from None
    key = (str(model), silence_s, threshold, maximum)
    with _VAD_LOCK:
        if _VAD_INSTANCE is not None and _VAD_KEY == key:
            return _VAD_INSTANCE
        try:
            import sherpa_onnx
        except ImportError as exc:
            raise SherpaVADSetupError(
                "Sherpa-ONNX غير مثبت. ثبّت requirements-sherpa-vad.txt في بيئة VEIO الاختيارية."
            ) from exc

        try:
            config = sherpa_onnx.VadModelConfig()
            config.silero_vad.model = str(model)
            config.silero_vad.threshold = threshold
            config.silero_vad.min_speech_duration = 0.25
            config.silero_vad.min_silence_duration = silence_s
            config.silero_vad.max_speech_duration = maximum
            detector = sherpa_onnx.VoiceActivityDetector(
                config,
                buffer_size_in_seconds=_MAX_BUFFER_SECONDS,
            )
        except Exception as exc:
            raise SherpaVADSetupError(
                f"تعذر تهيئة Sherpa Silero VAD ({type(exc).__name__}). "
                "تأكد أن إصدار sherpa-onnx وملف النموذج متوافقان."
            ) from None
        _VAD_INSTANCE, _VAD_KEY = detector, key
        return detector


def warm_up_sherpa_vad(*, max_speech_s: float = 25.0) -> str:
    """Validate package/model and create one stream without opening a microphone."""
    detector = get_sherpa_vad(max_speech_s=max_speech_s)
    try:
        detector.create_stream()
    except Exception as exc:
        raise SherpaVADSetupError(
            f"تعذر إنشاء تدفق Sherpa VAD ({type(exc).__name__})."
        ) from None
    return "sherpa-silero"


def _drain_one_segment(detector: Any, stream: Any, np: Any):
    """Process ready VAD windows and return the first completed speech segment."""
    while detector.is_ready(stream) or not detector.empty(stream):
        if detector.is_ready(stream):
            detector.process(stream)
        while not detector.empty(stream):
            segment = detector.front_of(stream)
            detector.pop(stream)
            samples = np.asarray(segment.samples, dtype="float32").reshape(-1)
            if samples.size >= MIN_RETURN_SAMPLES:
                return samples.copy()
    return None


def capture_utterance(
    stop_event: threading.Event | None = None,
    *,
    wait_start_s: float = 8.0,
    max_s: float = 25.0,
    end_silence_ms: int | None = None,
    device: int | str | None = None,
    detector: Any | None = None,
    stream_factory: Callable[..., Any] | None = None,
    clock: Callable[[], float] | None = None,
):
    """Capture one speech segment from the existing microphone owner.

    Dependencies are injectable for unit tests. Completed audio stays in memory
    and is returned as float32 mono samples at 16 kHz.
    """
    import numpy as np

    stop = stop_event or threading.Event()
    wait_limit = max(0.1, min(60.0, float(wait_start_s)))
    speech_limit = max(1.0, min(25.0, float(max_s)))
    try:
        if end_silence_ms is None:
            configured_silence = float(
                os.getenv("LOKY_SHERPA_VAD_MIN_SILENCE_S", "0.9")
            )
            silence_ms = int(max(0.2, min(2.5, configured_silence)) * 1000)
        else:
            silence_ms = max(200, min(2_500, int(end_silence_ms)))
    except (TypeError, ValueError):
        raise SherpaVADSetupError(
            "LOKY_SHERPA_VAD_MIN_SILENCE_S أو end_silence_ms يجب أن يكون قيمة رقمية صالحة."
        ) from None
    if stop.is_set():
        return None
    vad = detector if detector is not None else get_sherpa_vad(
        max_speech_s=speech_limit,
        min_silence_s=silence_ms / 1000.0,
    )
    if stream_factory is None:
        try:
            import sounddevice as sd
        except ImportError as exc:
            raise SherpaVADSetupError(
                "sounddevice غير متاح لفتح الميكروفون في وضع Sherpa VAD."
            ) from exc
        stream_factory = sd.InputStream
    now = clock or time.monotonic
    stream = vad.create_stream()
    started_at = None
    segment_max_s = speech_limit

    started_clock = now()
    try:
        with stream_factory(
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="float32",
            blocksize=READ_SAMPLES,
            device=device,
        ) as microphone:
            while not stop.is_set():
                elapsed = now() - started_clock
                if started_at is None and elapsed >= wait_limit:
                    return None
                if started_at is not None and now() - started_at >= segment_max_s:
                    try:
                        vad.flush(stream)
                    except Exception:
                        pass
                    return _drain_one_segment(vad, stream, np)

                samples, _overflowed = microphone.read(READ_SAMPLES)
                frame = np.asarray(samples, dtype="float32").reshape(-1)
                if frame.size == 0:
                    continue
                if frame.size > READ_SAMPLES:
                    frame = frame[:READ_SAMPLES]
                elif frame.size < READ_SAMPLES:
                    frame = np.pad(frame, (0, READ_SAMPLES - frame.size))
                stream.accept_waveform(SAMPLE_RATE, frame)

                completed = _drain_one_segment(vad, stream, np)
                if completed is not None:
                    return completed
                try:
                    if vad.is_speech_detected(stream) and started_at is None:
                        started_at = now()
                except AttributeError:
                    # Older sherpa-onnx wheels may not expose the live activity
                    # query. A finalized segment below still works; the wait
                    # timeout remains conservative.
                    pass
        return None
    except SherpaVADSetupError:
        raise
    except Exception as exc:
        raise SherpaVADSetupError(
            f"فشل التسجيل باستخدام Sherpa Silero VAD ({type(exc).__name__})."
        ) from None


def reset_cached_vad_for_tests() -> None:
    """Clear the cached native detector; intended for deterministic test isolation."""
    global _VAD_INSTANCE, _VAD_KEY
    with _VAD_LOCK:
        _VAD_INSTANCE = None
        _VAD_KEY = None


__all__ = [
    "SherpaVADSetupError",
    "capture_utterance",
    "get_sherpa_vad",
    "warm_up_sherpa_vad",
]
