"""Low-duty-cycle local Arabic wake-word listener for LOKY."""
from __future__ import annotations
import os
import threading
import numpy as np
try:
    import sounddevice as sd
except Exception:
    sd = None
from PySide6.QtCore import QThread, Signal
from loky_audio_gate import AdaptiveNoiseGate
try:
    from faster_whisper import WhisperModel  # اختياري: بدونه يعمل التطبيق ويتعطل التفريغ الصوتي فقط
except Exception:
    WhisperModel = None

class WakeWordWorker(QThread):
    activated = Signal()
    error_ready = Signal(str)
    status_ready = Signal(str)

    def __init__(self, phrase: str = "لونا"):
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
        return any(token in {"لونا", "luna", "لوك", "لوكي", "لوكى", "لووك", "لوكيي", "يالوك", "يالوكي"} for token in tokens)

    def cancel(self):
        self._stop_event.set()
        self.requestInterruption()
        if sd is not None:
            try:
                sd.stop()
            except Exception:
                pass

    def run(self):
        try:
            self.status_ready.emit("WAKE WORD ACTIVE  •  SAY LUNA")
            backend = str(os.environ.get("LOKY_WAKEWORD_BACKEND", "whisper-ar")).strip().lower()
            if backend in {"openwakeword", "open-wake-word"}:
                import os
                model_path = str(os.environ.get("LOKY_OPENWAKEWORD_MODEL_PATH", "")).strip().strip('"')
                if not model_path or not os.path.isfile(model_path):
                    self.error_ready.emit(
                        "openWakeWord يحتاج ملف نموذج LUNA مخصصًا. اضبط LOKY_OPENWAKEWORD_MODEL_PATH؛ لا يوجد نموذج عربي جاهز مضمّن."
                    )
                    return
                try:
                    from openwakeword.model import Model
                except ImportError:
                    self.error_ready.emit("openWakeWord غير مثبت. ثبّت الحزمة من requirements-optional.txt.")
                    return
                threshold = max(0.05, min(0.99, float(os.environ.get("LOKY_OPENWAKEWORD_THRESHOLD", "0.5"))))
                detector = Model(wakeword_models=[model_path])
                frame_samples = int(0.08 * 16000)  # openWakeWord works efficiently on 80 ms frames
                hits = 0
                while not self._stop_event.is_set() and not self.isInterruptionRequested():
                    frame = sd.rec(frame_samples, samplerate=16000, channels=1, dtype="int16", device=None)
                    sd.wait()
                    if self._stop_event.is_set() or self.isInterruptionRequested():
                        break
                    prediction = detector.predict(frame.reshape(-1))
                    score = max((float(value) for value in prediction.values()), default=0.0)
                    if score >= threshold:
                        hits += 1
                        if hits >= 2:
                            self.activated.emit()
                            break
                    else:
                        hits = 0
                return
            if backend not in {"whisper-ar", "whisper", "luna-ar"}:
                self.error_ready.emit("قيمة LOKY_WAKEWORD_BACKEND غير معروفة. استخدم whisper-ar أو openwakeword.")
                return
            if sd is None:
                self.error_ready.emit("تعذّر الوصول إلى المايكروفون: مكتبة sounddevice/PortAudio غير متاحة.")
                return
            if WhisperModel is None:
                self.error_ready.emit("خدمة التعرف الصوتي faster-whisper غير مثبّتة — ثبّتها لتشغيل التنبيه الصوتي")
                return
            # Lazy-loaded only after explicit user opt-in; compact CPU/int8 model.
            model = WhisperModel("base", device="cpu", compute_type="int8")
            # نوافذ متداخلة: كل ثانية نسمع آخر ~2 ثانية، فالاسم ميتقطعش بين نافذتين.
            tail = np.zeros(0, dtype="float32")
            gate = AdaptiveNoiseGate()
            while not self._stop_event.is_set() and not self.isInterruptionRequested():
                audio = sd.rec(int(1.0 * 16000), samplerate=16000, channels=1,
                               dtype="float32", device=None)
                sd.wait()
                if self._stop_event.is_set() or self.isInterruptionRequested():
                    break
                fresh = audio.reshape(-1)
                if fresh.size == 0:
                    continue
                samples = np.concatenate([tail, fresh])
                tail = fresh
                rms = float(np.sqrt(np.mean(np.square(samples))))
                if not gate.is_speech(rms):
                    continue
                peak = float(np.abs(samples).max())
                if 0 < peak < 0.35:  # ميكروفون واطي
                    samples = np.clip(samples * min(6.0, 0.6 / peak), -1.0, 1.0)
                segments, _ = model.transcribe(
                    samples, language="ar", beam_size=3, vad_filter=True,
                    condition_on_previous_text=False, temperature=0.0,
                    initial_prompt="لونا، LUNA، لوكي، لوك"
                )
                transcript = " ".join(segment.text.strip() for segment in segments).strip()
                if self.contains_wake_phrase(transcript):
                    self.activated.emit()
                    break
        except Exception as error:
            if not self._stop_event.is_set():
                self.error_ready.emit(f"{type(error).__name__}: {error}")
