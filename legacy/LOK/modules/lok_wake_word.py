"""Low-duty-cycle local Arabic wake-word listener for LOKY."""
from __future__ import annotations
import threading
import numpy as np
import sounddevice as sd
from PySide6.QtCore import QThread, Signal
from faster_whisper import WhisperModel

class WakeWordWorker(QThread):
    activated = Signal()
    error_ready = Signal(str)
    status_ready = Signal(str)

    def __init__(self, phrase: str = "لوك"):
        super().__init__()
        self.phrase = phrase
        self._stop_event = threading.Event()

    @staticmethod
    def normalize(text: str) -> str:
        text = (text or "").strip().lower()
        for mark in ("َ", "ً", "ُ", "ٌ", "ِ", "ٍ", "ْ", "ّ", "ـ"):
            text = text.replace(mark, "")
        return text.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي")

    @classmethod
    def contains_wake_phrase(cls, transcript: str) -> bool:
        tokens = cls.normalize(transcript).replace("،", " ").replace(",", " ").replace(".", " ").split()
        return any(token in {"لوك", "لوكي"} for token in tokens)

    def cancel(self):
        self._stop_event.set()
        self.requestInterruption()
        try:
            sd.stop()
        except Exception:
            pass

    def run(self):
        try:
            self.status_ready.emit("WAKE WORD ACTIVE  •  SAY LOK")
            # Lazy-loaded only after explicit user opt-in; compact CPU/int8 model.
            model = WhisperModel("tiny", device="cpu", compute_type="int8")
            while not self._stop_event.is_set() and not self.isInterruptionRequested():
                audio = sd.rec(int(1.6 * 16000), samplerate=16000, channels=1,
                               dtype="float32", device=None)
                sd.wait()
                if self._stop_event.is_set() or self.isInterruptionRequested():
                    break
                samples = audio.reshape(-1)
                if samples.size == 0:
                    continue
                rms = float(np.sqrt(np.mean(np.square(samples))))
                if rms < 0.012:
                    continue
                segments, _ = model.transcribe(
                    samples, language="ar", beam_size=1, vad_filter=True,
                    condition_on_previous_text=False, temperature=0.0
                )
                transcript = " ".join(segment.text.strip() for segment in segments).strip()
                if self.contains_wake_phrase(transcript):
                    self.activated.emit()
                    break
        except Exception as error:
            if not self._stop_event.is_set():
                self.error_ready.emit(f"{type(error).__name__}: {error}")
