# -*- coding: utf-8 -*-
"""Capability: CAP-background_voice (الكلام دون فتح الواجهة).

محرك أحداث ومعالجة محلي للاستيقاظ والتقاط الأمر، وليس مستمع ميكروفون مكتملًا
أو تكاملًا متصلًا بالتطبيق الرئيسي في الوضع الحالي.

حدود التنفيذ الفعلية:
- `BackgroundListener` يعالج إطارات صوتية ودرجات wake score ونصوصًا يمررها له المستدعي.
- `run_background_loop` يستقبل `stream_factory` و`oww_loader` و`vosk_loader` بالحقن.
  دالتا التحميل هنا تتحققان من توفر الاعتماديات فقط؛ لا تنشئان نموذجًا أو Vosk
  Recognizer ولا تحولان الإطارات إلى نص.
- لا تستدعي `main.py` هذه الوحدة. مستمع التطبيق الحالي هو
  `modules/core/core_voice/lok_wake_word.py` ويستخدم `faster-whisper` افتراضيًا،
  أو `openwakeword` عند تحديد نموذج LUNA مخصص.
- لا تنفذ الوحدة أي أمر نظام بنفسها؛ تصدر أحداثًا لتستهلكها طبقة أعلى.
- لا يُدّعى وجود استماع فعلي أو مسار صوتي حي في هذه الوحدة قبل إضافة محول
  stream/model حقيقي وربطه بالتطبيق واختباره على Windows.

متطلبات البيئة ذات الصلة:
- `sounddevice` موجود بالفعل في `requirements.txt` الأساسي؛ لا يحتاج المستخدم
  إلى تثبيت مجموعة الإضافات الاختيارية كلها لتوفيره.
- `openwakeword` و`vosk` اختياريان وموجودان في
  `requirements-optional.txt`، لكن تثبيتهما وحده لا يربط هذه الوحدة بالمستمع
  الفعلي ولا يوفر نموذج LUNA مخصصًا.
- المستمع الفعلي الحالي يستخدم `faster-whisper` في الوضع الافتراضي؛ ومسار
  `openwakeword` يتطلب ملف نموذج محليًا عبر
  `LOKY_OPENWAKEWORD_MODEL_PATH`.

للتجربة المستقلة فقط، يمكن تثبيت الكاشفين دون تنزيل بقية الحزم الاختيارية:
`python -m pip install openwakeword vosk`
"""
from __future__ import annotations

import os
import re
import struct
from dataclasses import dataclass, field

FEATURE_ID = "CAP-background_voice"
FEATURE_NAME = "الكلام دون فتح الواجهة"

SETUP_GUIDE = [
    "1) هذه الوحدة محرك معالجة بالحقن وليست مستمع ميكروفون موصولًا بالتطبيق؛ يلزم stream/model adapter حقيقي.",
    "2) sounddevice موجود في requirements.txt الأساسي. للتجربة المستقلة فقط: python -m pip install openwakeword vosk.",
    "3) مستمع التطبيق الحالي يستخدم faster-whisper؛ ومسار openwakeword يحتاج نموذج LUNA محليًا عبر LOKY_OPENWAKEWORD_MODEL_PATH.",
]

STATE_NEEDS_SETUP = "unavailable_needs_setup"
STATE_OK = "ok"

EVENT_WAKE = "wake_detected"
EVENT_COMMAND = "command_captured"
EVENT_LISTENING = "listening"

DEFAULT_WAKE_PHRASE = "لونا"

_WAKE_VARIANTS = (
    "لونا", "لوكي", "لونة", "luna", "hey luna", "يا لونا", "لوكي لونا",
    "لوسي", "لونا هلا", "hello luna",
)

_NORMALIZE_MAP = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه", "ـ": "",
})
_DIACRITICS = re.compile(r"[\u064b-\u065f\u0670]")
_SPACES = re.compile(r"\s+")


def normalize_wake_text(value: str) -> str:
    text = str(value or "").strip().translate(_NORMALIZE_MAP)
    text = _DIACRITICS.sub("", text)
    text = _SPACES.sub(" ", text)
    return text.casefold()


def transcript_contains_wake(transcript: str, phrase: str = DEFAULT_WAKE_PHRASE) -> bool:
    text = normalize_wake_text(transcript)
    if not text:
        return False
    targets = [normalize_wake_text(phrase)] if phrase else []
    targets += [normalize_wake_text(v) for v in _WAKE_VARIANTS]
    for target in targets:
        if not target:
            continue
        pattern = r"(?:^|\s)" + re.escape(target) + r"(?:\s|$)"
        if re.search(pattern, text):
            return True
    return False


def frame_rms(frame: bytes) -> float:
    if not frame:
        return 0.0
    samples = struct.unpack(f"<{len(frame) // 2}h", frame[: (len(frame) // 2) * 2])
    if not samples:
        return 0.0
    return (sum(s * s for s in samples) / len(samples)) ** 0.5


@dataclass
class AdaptiveNoiseFloor:
    """أرضية ضوضاء تكيفية (نمط Platypush): EMA بطيئة + نسبة عتبة مع hysteresis."""

    ratio: float = 3.0
    exit_ratio: float = 2.0
    floor: float = 100.0
    alpha: float = 0.05

    def threshold_enter(self) -> float:
        return self.floor * self.ratio

    def threshold_exit(self) -> float:
        return self.floor * self.exit_ratio

    def update(self, level: float, is_speech: bool) -> None:
        if is_speech:
            return
        if level >= self.threshold_enter():
            return
        self.floor += self.alpha * (max(level, 1.0) - self.floor)


@dataclass
class EnergyVAD:
    """VAD طاقة خالص مع hysteresis وتصويت نافذة منزلقة أغلبية."""

    window: int = 5
    hangover: int = 8
    floor: AdaptiveNoiseFloor = field(default_factory=AdaptiveNoiseFloor)
    _votes: list = field(default_factory=list)
    _active: bool = False
    _quiet_frames: int = 0
    last_loud: bool = False

    def is_speech(self, frame: bytes) -> bool:
        level = frame_rms(frame)
        enter = self.floor.threshold_enter()
        loud = level >= (enter if not self._active else self.floor.threshold_exit())
        spike = level >= enter * 2
        self.last_loud = loud
        self._votes.append(loud)
        if len(self._votes) > self.window:
            self._votes.pop(0)
        majority = sum(self._votes) > len(self._votes) / 2
        if spike or majority:
            self._active = True
            self._quiet_frames = 0
        elif self._active:
            self._quiet_frames += 1
            if self._quiet_frames >= self.hangover:
                self._active = False
        self.floor.update(level, self._active)
        return self._active


@dataclass
class WakeStateMachine:
    """آلة حالات الاستيقاظ: سكون → استيقاظ → التقاط أمر → إصدار + فترة تهدئة."""

    patience_frames: int = 15
    min_command_frames: int = 3
    max_command_frames: int = 250
    cooldown_frames: int = 25
    state: str = "idle"
    _captured: int = 0
    _quiet: int = 0
    _cooldown: int = 0

    def on_speech_frame(self) -> str:
        if self._cooldown > 0:
            self._cooldown -= 1
            if self._cooldown == 0:
                self.reset()
            return self.state
        if self.state == "idle":
            self.state = "wake"
            return EVENT_WAKE
        if self.state == "wake":
            self.state = "capturing"
        if self.state == "capturing":
            self._captured += 1
            self._quiet = 0
            if self._captured >= self.max_command_frames:
                return self.finish("max_length")
        return self.state

    def on_silence_frame(self) -> str:
        if self._cooldown > 0:
            self._cooldown -= 1
            if self._cooldown == 0:
                self.reset()
            return self.state
        if self.state == "capturing":
            self._quiet += 1
            if self._quiet >= self.patience_frames:
                return self.finish("endpoint")
            return self.state
        if self.state == "wake":
            self._quiet += 1
            if self._quiet >= self.patience_frames:
                self.reset()
                return "wake_timeout"
        return self.state

    def finish(self, reason: str) -> str:
        event = EVENT_COMMAND if self._captured >= self.min_command_frames else "command_too_short"
        self.state = "cooldown"
        self._cooldown = self.cooldown_frames
        self._captured = 0
        self._quiet = 0
        return event

    def reset(self) -> None:
        self.state = "idle"
        self._captured = 0
        self._quiet = 0


class BackgroundListener:
    """منسّق الاستماع الخلفي: VAD → كاشفات مستحقة → آلة حالات → أحداث."""

    def __init__(self, wake_threshold: float = 0.5, wake_phrase: str = DEFAULT_WAKE_PHRASE,
                 vad: EnergyVAD | None = None, machine: WakeStateMachine | None = None) -> None:
        self.wake_threshold = float(wake_threshold)
        self.wake_phrase = wake_phrase or DEFAULT_WAKE_PHRASE
        self.vad = vad or EnergyVAD()
        self.machine = machine or WakeStateMachine()
        self.command_frames: list[bytes] = []

    def detect_wake_by_model(self, score) -> bool:
        try:
            return float(score) >= self.wake_threshold
        except (TypeError, ValueError):
            return False

    def process(self, frame: bytes, wake_score=None, transcript: str = "") -> list[dict]:
        events = []
        self.vad.is_speech(frame)
        loud = self.vad.last_loud
        model_hit = self.detect_wake_by_model(wake_score) if wake_score is not None else False
        transcript_hit = transcript_contains_wake(transcript, self.wake_phrase) if transcript else False
        if loud or model_hit:
            outcome = self.machine.on_speech_frame()
            if outcome == EVENT_WAKE:
                self.command_frames = [frame] if loud else []
                events.append({
                    "event": EVENT_WAKE,
                    "via": "model" if model_hit else ("transcript" if transcript_hit else "vad"),
                    "phrase": self.wake_phrase,
                })
            elif outcome == EVENT_COMMAND:
                if loud and self.machine.state == "cooldown":
                    self.command_frames.append(frame)
                events.append({
                    "event": EVENT_COMMAND,
                    "frames": len(self.command_frames),
                    "duration_hint_ms": len(self.command_frames) * 30,
                })
                self.command_frames = []
            elif outcome == "command_too_short":
                events.append({"event": "command_too_short"})
                self.command_frames = []
            elif outcome == "wake_timeout":
                events.append({"event": "wake_timeout"})
            else:
                if loud:
                    self.command_frames.append(frame)
        else:
            was_capturing = self.machine.state == "capturing"
            outcome = self.machine.on_silence_frame()
            if was_capturing and self.machine.state == "capturing":
                self.command_frames.append(frame)
            if outcome == EVENT_COMMAND:
                events.append({
                    "event": EVENT_COMMAND,
                    "frames": len(self.command_frames),
                    "duration_hint_ms": len(self.command_frames) * 30,
                })
                self.command_frames = []
            elif outcome == "command_too_short":
                events.append({"event": "command_too_short"})
                self.command_frames = []
            elif outcome == "wake_timeout":
                events.append({"event": "wake_timeout"})
        return events

    def snapshot(self) -> dict:
        return {
            "state": self.machine.state,
            "captured_frames": len(self.command_frames),
            "noise_floor": round(self.vad.floor.floor, 1),
        }


def deps_available(oww_loader, vosk_loader) -> dict:
    try:
        oww = oww_loader()
    except Exception:
        oww = None
    try:
        vosk = vosk_loader()
    except Exception:
        vosk = None
    return {"openwakeword": oww is not None, "vosk": vosk is not None}


def build_listener_from_env() -> BackgroundListener:
    return BackgroundListener(
        wake_threshold=float(os.environ.get("LUNA_WAKE_THRESHOLD", "0.5") or 0.5),
        wake_phrase=os.environ.get("LUNA_WAKE_PHRASE", DEFAULT_WAKE_PHRASE) or DEFAULT_WAKE_PHRASE,
    )


def run_background_loop(stream_factory, oww_loader, vosk_loader, on_event, env=None) -> dict:
    """حلقة استماع محلية; كل المصادر محقونة — بلا تبعيات تُرجع حالة إعداد صادقة."""
    deps = deps_available(oww_loader, vosk_loader)
    if not any(deps.values()):
        return {
            "state": STATE_NEEDS_SETUP,
            "setup_guide": SETUP_GUIDE,
            "deps": deps,
            "reason_ar": "لا يوجد أي كاشف متاح: ثبّت openwakeword أو vosk على الأقل.",
        }
    listener = build_listener_from_env()
    try:
        stream = stream_factory()
    except Exception as exc:
        return {
            "state": STATE_NEEDS_SETUP,
            "setup_guide": SETUP_GUIDE,
            "deps": deps,
            "reason_ar": f"تعذّر فتح الميكروفون: {exc}",
        }
    events_emitted = 0
    try:
        for chunk in stream:
            payload = chunk if isinstance(chunk, dict) else {"frame": chunk}
            events = listener.process(
                payload.get("frame", b""),
                wake_score=payload.get("wake_score"),
                transcript=payload.get("transcript", ""),
            )
            for event in events:
                events_emitted += 1
                on_event(event)
    except Exception as exc:
        return {
            "state": "error_stream_failed",
            "reason_ar": f"انقطع مصدر الصوت: {type(exc).__name__}: {exc}",
            "events_emitted": events_emitted,
        }
    return {
        "state": STATE_OK,
        "deps": deps,
        "events_emitted": events_emitted,
        "snapshot": listener.snapshot(),
    }
