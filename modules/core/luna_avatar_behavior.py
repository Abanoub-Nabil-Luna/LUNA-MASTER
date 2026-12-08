"""Natural, renderer-independent behavior engine for the LUNA digital human.

The engine produces VRM 1.0 expressions, ARKit-compatible facial coefficients,
gaze, head motion, breathing, visemes, and non-repeating idle micro-actions.
It has no Qt, GPU, model, network, or audio-device dependency.

A renderer can consume :class:`AvatarFrame` directly. The current Qt avatar uses
a compatibility adapter; a future VRM/3D renderer can consume the same frame.
"""
from __future__ import annotations

import math
import random
import unicodedata
from dataclasses import asdict, dataclass
from typing import Any


_STATES = {"ready", "listening", "thinking", "speaking", "error", "offline"}
_VRM_PRESETS = (
    "neutral", "happy", "angry", "sad", "relaxed", "surprised",
    "aa", "ih", "ou", "ee", "oh", "blink", "blinkLeft", "blinkRight",
    "lookUp", "lookDown", "lookLeft", "lookRight",
)
_VISEMES = {
    "a": "aa", "aa": "aa", "ah": "aa", "0": "aa",
    "i": "ih", "ih": "ih", "ee": "ee", "e": "ee",
    "u": "ou", "ou": "ou", "oo": "ou",
    "o": "oh", "oh": "oh",
}
_EMOTION_ALIASES = {
    "excited": "happy", "joy": "happy", "glad": "happy",
    "anxious": "concerned", "worried": "concerned", "concern": "concerned",
    "curiosity": "curious", "interested": "curious",
    "concentration": "focused", "thinking": "focused",
    "tired": "relaxed", "calm": "relaxed", "neutral": "neutral",
    "mixed": "neutral",
}
_EMOTIONS = {
    "neutral": {},
    "happy": {"happy": 0.62},
    "sad": {"sad": 0.60},
    "angry": {"angry": 0.52},
    "relaxed": {"relaxed": 0.58},
    "surprised": {"surprised": 0.58},
    "curious": {"custom:curious": 0.55},
    "concerned": {"custom:concerned": 0.58},
    "focused": {"custom:focused": 0.48},
}
_ARKIT_EMOTIONS = {
    "neutral": {},
    "happy": {
        "mouthSmileLeft": 0.22, "mouthSmileRight": 0.24,
        "cheekSquintLeft": 0.08, "cheekSquintRight": 0.09,
        "eyeSquintLeft": 0.04, "eyeSquintRight": 0.04,
    },
    "sad": {
        "browInnerUp": 0.30, "mouthFrownLeft": 0.20,
        "mouthFrownRight": 0.22, "eyeSquintLeft": 0.06,
        "eyeSquintRight": 0.06,
    },
    "angry": {
        "browDownLeft": 0.24, "browDownRight": 0.25,
        "noseSneerLeft": 0.06, "noseSneerRight": 0.06,
        "mouthFrownLeft": 0.12, "mouthFrownRight": 0.12,
    },
    "relaxed": {
        "mouthSmileLeft": 0.06, "mouthSmileRight": 0.06,
        "eyeSquintLeft": 0.04, "eyeSquintRight": 0.04,
    },
    "surprised": {
        "browInnerUp": 0.32, "eyeWideLeft": 0.20,
        "eyeWideRight": 0.20, "jawOpen": 0.10,
    },
    "curious": {
        "browInnerUp": 0.15, "browOuterUpLeft": 0.20,
        "mouthPucker": 0.035,
    },
    "concerned": {
        "browInnerUp": 0.25, "browDownLeft": 0.08,
        "browDownRight": 0.06, "mouthFrownLeft": 0.09,
        "mouthFrownRight": 0.10,
    },
    "focused": {
        "browDownLeft": 0.10, "browDownRight": 0.10,
        "eyeSquintLeft": 0.08, "eyeSquintRight": 0.08,
    },
}
_REACTIONS = {
    "greeting": {"emotion": "happy", "weight": 0.34, "yaw": 0.0, "pitch": -2.0, "roll": 1.4, "nod": 0.0, "duration": 1.25},
    "acknowledge": {"emotion": "relaxed", "weight": 0.20, "yaw": 0.0, "pitch": 0.0, "roll": 0.0, "nod": 2.8, "duration": 0.85},
    "curious": {"emotion": "curious", "weight": 0.62, "yaw": 2.5, "pitch": -1.5, "roll": 4.0, "nod": 0.0, "duration": 1.35},
    "amused": {"emotion": "happy", "weight": 0.48, "yaw": -1.0, "pitch": 0.0, "roll": 2.0, "nod": 0.0, "duration": 1.45},
    "concerned": {"emotion": "concerned", "weight": 0.58, "yaw": 0.0, "pitch": 1.8, "roll": -1.0, "nod": 0.0, "duration": 1.6},
    "surprised": {"emotion": "surprised", "weight": 0.65, "yaw": 0.0, "pitch": -2.4, "roll": 0.0, "nod": 0.0, "duration": 0.95},
    "thinking": {"emotion": "focused", "weight": 0.38, "yaw": -2.0, "pitch": -3.0, "roll": -2.0, "nod": 0.0, "duration": 1.8},
    "encourage": {"emotion": "happy", "weight": 0.28, "yaw": 0.0, "pitch": -0.8, "roll": 0.0, "nod": 2.0, "duration": 1.0},
    "listen": {"emotion": "relaxed", "weight": 0.12, "yaw": 0.0, "pitch": 0.8, "roll": 2.0, "nod": 0.0, "duration": 1.2},
    "apologetic": {"emotion": "sad", "weight": 0.28, "yaw": 0.0, "pitch": 2.0, "roll": -1.0, "nod": 0.0, "duration": 1.1},
}


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, float(value)))


def _approach(current: float, target: float, rate: float, dt: float) -> float:
    return target + (current - target) * math.exp(-rate * dt)


def _smooth01(value: float) -> float:
    value = _clamp(value)
    return value * value * (3.0 - 2.0 * value)


@dataclass(frozen=True)
class AvatarFrame:
    """One renderer-neutral animation frame.

    VRM expression values and ARKit blendshape values are normalized to [0, 1].
    Head rotations are degrees; look_at coordinates are normalized to [-1, 1].
    """
    time: float
    state: str
    emotion: str
    reaction: str
    vrm_expressions: dict[str, float]
    custom_expressions: dict[str, float]
    arkit_blendshapes: dict[str, float]
    look_at: dict[str, float]
    head_rotation: dict[str, float]
    body_motion: dict[str, float]
    speech_level: float

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-friendly copy for a renderer bridge."""
        return asdict(self)


class LunaAvatarBehaviorEngine:
    """Procedural human-like behavior with layered, interruptible animation.

    The engine deliberately does not infer a user's emotional state by itself.
    The application may pass a low-confidence cue from its local text analyzer;
    neutral/uncertain input remains neutral.
    """

    def __init__(self, seed: int | None = None) -> None:
        self._rng = random.Random(seed)
        self._time = 0.0
        self._state = "ready"
        self._enabled = True

        self._emotion = "neutral"
        self._emotion_intensity = 0.0
        self._emotion_remaining = 0.0
        self._emotion_confidence = 0.0

        self._reaction = ""
        self._reaction_elapsed = 0.0
        self._reaction_duration = 0.0
        self._reaction_intensity = 0.0
        self._last_reaction = ""

        self._attention_target: tuple[float, float] | None = None
        self._gaze = [0.0, 0.0]
        self._gaze_goal = [0.0, 0.0]
        self._saccade_remaining = self._rng.uniform(0.8, 2.2)

        self._blink_remaining = self._rng.uniform(2.0, 4.8)
        self._blink_elapsed: float | None = None
        self._blink_duration = 0.15
        self._blink_weight = 0.0
        self._double_blink_pending = False

        self._micro_remaining = self._rng.uniform(4.0, 8.0)
        self._micro_kind = ""
        self._micro_elapsed = 0.0
        self._micro_duration = 0.9
        self._micro_amplitude = 1.0
        self._last_micro_kind = ""

        self._viseme = ""
        self._viseme_weight = 0.0
        self._audio_level = 0.0
        self._expression_values: dict[str, float] = {}
        self._custom_values: dict[str, float] = {}
        self._arkit_values: dict[str, float] = {}
        self._micro_sign = -1.0 if self._rng.random() < 0.5 else 1.0

        self._breath_period = self._rng.uniform(3.1, 4.4)
        self._breath_phase = self._rng.uniform(0.0, math.tau)

    @property
    def state(self) -> str:
        return self._state

    @property
    def emotion(self) -> str:
        return self._emotion

    @property
    def enabled(self) -> bool:
        return self._enabled

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = bool(enabled)
        if not self._enabled:
            self._reaction = ""
            self._micro_kind = ""
            self._blink_elapsed = None
            self._blink_weight = 0.0
            self._viseme = ""
            self._viseme_weight = 0.0
            self._audio_level = 0.0

    def set_state(self, state: str) -> bool:
        state = str(state or "ready").strip().lower()
        if state not in _STATES:
            state = "ready"
        changed = state != self._state
        self._state = state
        if state == "offline":
            self._reaction = ""
            self._micro_kind = ""
            self.clear_attention_target()
            self._viseme = ""
            self._viseme_weight = 0.0
            self._audio_level = 0.0
        elif changed and state == "listening":
            self.trigger_reaction("listen")
        elif changed and state == "thinking":
            self.trigger_reaction("thinking")
        return changed

    def set_emotion(
        self,
        emotion: str,
        intensity: float = 0.55,
        confidence: float = 1.0,
        duration: float = 3.5,
    ) -> bool:
        """Set a soft expression cue; uncertain classifier output is ignored."""
        key = str(emotion or "neutral").strip().lower()
        key = _EMOTION_ALIASES.get(key, key)
        if key not in _EMOTIONS:
            return False
        confidence = _clamp(confidence)
        if confidence < 0.30:
            return False
        if key == "neutral":
            intensity = 0.0
        self._emotion = key
        self._emotion_confidence = confidence
        self._emotion_intensity = _clamp(intensity) * confidence
        self._emotion_remaining = max(0.0, min(float(duration), 30.0))
        return True

    def trigger_reaction(self, name: str, intensity: float = 1.0) -> bool:
        """Start an interruptible reaction; timing and amplitude vary slightly."""
        name = str(name or "").strip().lower()
        profile = _REACTIONS.get(name)
        if profile is None or not self._enabled or self._state == "offline":
            return False
        self._reaction = name
        self._reaction_elapsed = 0.0
        self._reaction_duration = profile["duration"] * self._rng.uniform(0.90, 1.12)
        self._reaction_intensity = _clamp(intensity)
        self._last_reaction = name
        return True

    def set_attention_target(self, x: float | None, y: float | None = None) -> None:
        """Set a normalized gaze target. None returns to natural gaze exploration."""
        if x is None:
            self._attention_target = None
            return
        self._attention_target = (_clamp(x, -1.0, 1.0), _clamp(y or 0.0, -1.0, 1.0))

    def clear_attention_target(self) -> None:
        self._attention_target = None

    def set_viseme(self, name: str | None, weight: float = 0.0) -> None:
        """Set a VRM phoneme (aa/ih/ee/oh/ou), typically from TTS alignment."""
        key = str(name or "").strip().lower()
        self._viseme = _VISEMES.get(key, key if key in {"aa", "ih", "ee", "oh", "ou"} else "")
        self._viseme_weight = _clamp(weight) if self._viseme else 0.0

    def set_audio_level(self, level: float) -> None:
        """Fallback mouth activity from normalized audio RMS when phonemes are absent."""
        self._audio_level = _clamp(level)

    def _update_blink(self, dt: float) -> float:
        if not self._enabled or self._state == "offline":
            self._blink_weight = 0.0
            return 0.0
        if self._blink_elapsed is None:
            self._blink_remaining -= dt
            if self._blink_remaining <= 0.0:
                self._blink_elapsed = 0.0
                self._blink_duration = self._rng.uniform(0.115, 0.185)
            else:
                return 0.0
        self._blink_elapsed += dt
        p = _clamp(self._blink_elapsed / self._blink_duration)
        self._blink_weight = math.sin(math.pi * p) ** 0.85
        if p >= 1.0:
            self._blink_elapsed = None
            if self._double_blink_pending:
                self._blink_remaining = self._rng.uniform(0.08, 0.18)
                self._double_blink_pending = False
            else:
                self._double_blink_pending = self._rng.random() < 0.14
                self._blink_remaining = self._rng.uniform(2.2, 5.6)
                if self._double_blink_pending:
                    self._blink_remaining = self._rng.uniform(0.08, 0.18)
        return self._blink_weight

    def _update_gaze(self, dt: float) -> tuple[float, float]:
        if not self._enabled or self._state == "offline":
            goal = (0.0, 0.0)
        elif self._attention_target is not None:
            goal = self._attention_target
        elif self._state == "thinking":
            goal = (-0.35 + 0.18 * math.sin(self._time / 2.3), -0.48)
        else:
            self._saccade_remaining -= dt
            if self._saccade_remaining <= 0.0:
                # Small, irregular saccades; avoid constant left/right scanning.
                self._gaze_goal = [
                    self._rng.uniform(-0.34, 0.34),
                    self._rng.uniform(-0.20, 0.20),
                ]
                self._saccade_remaining = self._rng.uniform(0.9, 3.1)
            goal = tuple(self._gaze_goal)
        rate = 11.0 if self._attention_target is not None else 6.5
        self._gaze[0] = _approach(self._gaze[0], goal[0], rate, dt)
        self._gaze[1] = _approach(self._gaze[1], goal[1], rate, dt)
        return self._gaze[0], self._gaze[1]

    def _update_micro_motion(self, dt: float) -> tuple[float, float, float]:
        if not self._enabled or self._state in {"offline", "error"}:
            return 0.0, 0.0, 0.0
        if not self._micro_kind:
            self._micro_remaining -= dt
            if self._micro_remaining <= 0.0:
                kinds = ["glance", "tilt", "settle", "micro_nod"]
                if self._last_micro_kind in kinds:
                    kinds.remove(self._last_micro_kind)
                self._micro_kind = self._rng.choice(kinds)
                self._micro_elapsed = 0.0
                self._micro_duration = self._rng.uniform(0.55, 1.35)
                self._micro_amplitude = self._rng.uniform(0.65, 1.2)
                self._micro_sign = -1.0 if self._rng.random() < 0.5 else 1.0
                self._last_micro_kind = self._micro_kind
                self._micro_remaining = self._rng.uniform(4.0, 9.0)
        if not self._micro_kind:
            return 0.0, 0.0, 0.0
        self._micro_elapsed += dt
        p = _clamp(self._micro_elapsed / self._micro_duration)
        envelope = math.sin(math.pi * p) ** 0.8
        amp = self._micro_amplitude * envelope
        yaw = pitch = roll = 0.0
        if self._micro_kind == "glance":
            yaw = self._micro_sign * 1.8 * amp
        elif self._micro_kind == "tilt":
            roll = self._micro_sign * 2.2 * amp
        elif self._micro_kind == "micro_nod":
            pitch = 1.1 * math.sin(math.pi * p) * amp
        elif self._micro_kind == "settle":
            yaw = 0.6 * math.sin(math.pi * p) * amp
            roll = -0.5 * math.sin(math.pi * p) * amp
        if p >= 1.0:
            self._micro_kind = ""
            self._micro_remaining = self._rng.uniform(4.0, 9.0)
        return yaw, pitch, roll

    def _emotion_weight(self, dt: float) -> float:
        if self._emotion == "neutral":
            return 0.0
        if self._emotion_remaining > 0.0:
            self._emotion_remaining = max(0.0, self._emotion_remaining - dt)
        else:
            self._emotion_intensity = _approach(self._emotion_intensity, 0.0, 0.9, dt)
            if self._emotion_intensity < 0.008:
                self._emotion = "neutral"
                self._emotion_intensity = 0.0
        return self._emotion_intensity

    def step(self, dt: float) -> AvatarFrame:
        """Advance the behavior simulation and return one normalized frame."""
        dt = max(0.0, min(float(dt), 0.1))
        self._time += dt
        if not self._enabled:
            return self._neutral_frame()

        blink = self._update_blink(dt)
        gaze_x, gaze_y = self._update_gaze(dt)
        micro_yaw, micro_pitch, micro_roll = self._update_micro_motion(dt)
        emotion_weight = self._emotion_weight(dt)

        vrm = {name: 0.0 for name in _VRM_PRESETS}
        custom: dict[str, float] = {}
        arkit: dict[str, float] = {}

        for name, value in _EMOTIONS[self._emotion].items():
            target = emotion_weight * value
            if name.startswith("custom:"):
                custom[name.split(":", 1)[1]] = target
            elif name in vrm:
                vrm[name] = target

        emotion_face = _ARKIT_EMOTIONS.get(self._emotion, {})
        for name, value in emotion_face.items():
            arkit[name] = value * emotion_weight

        reaction_yaw = reaction_pitch = reaction_roll = reaction_nod = 0.0
        reaction_name = self._reaction
        if self._reaction and self._reaction in _REACTIONS:
            profile = _REACTIONS[self._reaction]
            self._reaction_elapsed += dt
            p = _clamp(self._reaction_elapsed / max(0.01, self._reaction_duration))
            envelope = math.sin(math.pi * p) ** 0.85
            weight = envelope * self._reaction_intensity
            reaction_emotion = profile["emotion"]
            for name, value in _EMOTIONS[reaction_emotion].items():
                target = weight * profile["weight"] * value
                if name.startswith("custom:"):
                    key = name.split(":", 1)[1]
                    custom[key] = max(custom.get(key, 0.0), target)
                else:
                    vrm[name] = max(vrm.get(name, 0.0), target)
            for name, value in _ARKIT_EMOTIONS[reaction_emotion].items():
                arkit[name] = max(arkit.get(name, 0.0), value * weight * profile["weight"])
            reaction_yaw = profile["yaw"] * weight
            reaction_pitch = profile["pitch"] * weight
            reaction_roll = profile["roll"] * weight
            reaction_nod = profile["nod"] * math.sin(math.tau * p) * weight
            if p >= 1.0:
                self._reaction = ""
        else:
            reaction_name = ""

        # VRM standard expression names for auto blink and lip sync.
        vrm["blink"] = blink
        vrm["blinkLeft"] = blink
        vrm["blinkRight"] = blink
        if self._viseme:
            vrm[self._viseme] = self._viseme_weight
        speech_level = max(self._audio_level, self._viseme_weight)
        if not self._viseme:
            # RMS fallback is intentionally subtle; a TTS phoneme stream wins.
            vrm["aa"] = max(vrm["aa"], speech_level * 0.52)

        if gaze_x > 0.06:
            vrm["lookRight"] = min(1.0, gaze_x)
        elif gaze_x < -0.06:
            vrm["lookLeft"] = min(1.0, -gaze_x)
        if gaze_y > 0.06:
            vrm["lookDown"] = min(1.0, gaze_y)
        elif gaze_y < -0.06:
            vrm["lookUp"] = min(1.0, -gaze_y)

        arkit["eyeBlinkLeft"] = blink
        arkit["eyeBlinkRight"] = blink
        arkit["eyeLookOutLeft"] = max(0.0, gaze_x)
        arkit["eyeLookInRight"] = max(0.0, gaze_x)
        arkit["eyeLookInLeft"] = max(0.0, -gaze_x)
        arkit["eyeLookOutRight"] = max(0.0, -gaze_x)
        arkit["eyeLookUpLeft"] = arkit["eyeLookUpRight"] = max(0.0, -gaze_y)
        arkit["eyeLookDownLeft"] = arkit["eyeLookDownRight"] = max(0.0, gaze_y)
        arkit["jawOpen"] = max(arkit.get("jawOpen", 0.0), speech_level * 0.62)
        if self._viseme:
            # Viseme channels are also retained by name for ARKit/custom rigs.
            arkit["viseme_" + self._viseme] = self._viseme_weight

        # Smooth expression channels to avoid snapping between facial poses.
        vrm = self._smooth_values("vrm", vrm, dt, rate=9.0)
        custom = self._smooth_values("custom", custom, dt, rate=7.5)
        arkit = self._smooth_values("arkit", arkit, dt, rate=9.0)
        # Bridge contract: the VRM preset channels are always present (zeros
        # included) so renderers can bind once and never re-scan key sets;
        # jawOpen is the ARKit channel the lip-sync bridge always reads.
        vrm = {name: _clamp(vrm.get(name, 0.0)) for name in _VRM_PRESETS}
        arkit["jawOpen"] = _clamp(arkit.get("jawOpen", 0.0))
        # الرمشة رِفلَكس سريع (0.115-0.185 ثانية): التنعيم بيبلّط قمّتها،
        # فبتتمرّر خام لتفضل واضحة ومقروءة للريندرر.
        raw_blink = _clamp(blink)
        vrm["blink"] = vrm["blinkLeft"] = vrm["blinkRight"] = raw_blink
        arkit["eyeBlinkLeft"] = arkit["eyeBlinkRight"] = raw_blink

        breath = math.sin(math.tau * self._time / self._breath_period + self._breath_phase)
        idle_sway = math.sin(self._time / 4.7) * 0.45 if self._state == "ready" else 0.18 * math.sin(self._time / 5.2)
        head = {
            "yaw": _clamp((gaze_x * 6.0 + micro_yaw + reaction_yaw), -12.0, 12.0),
            "pitch": _clamp((-gaze_y * 4.0 + micro_pitch + reaction_pitch + reaction_nod), -9.0, 9.0),
            "roll": _clamp((idle_sway + micro_roll + reaction_roll), -8.0, 8.0),
        }
        body = {
            "breath": 0.5 + 0.5 * breath,
            "lean": _clamp((reaction_pitch * 0.025), -0.15, 0.15),
            "shoulder_sway": math.sin(self._time / 5.1) * 0.018 if self._state != "offline" else 0.0,
        }
        return AvatarFrame(
            time=round(self._time, 4),
            state=self._state,
            emotion=self._emotion,
            reaction=reaction_name,
            vrm_expressions={k: _clamp(v) for k, v in vrm.items()},
            custom_expressions={k: _clamp(v) for k, v in custom.items()},
            arkit_blendshapes={k: _clamp(v) for k, v in arkit.items()},
            look_at={"x": _clamp(gaze_x, -1.0, 1.0), "y": _clamp(gaze_y, -1.0, 1.0)},
            head_rotation=head,
            body_motion=body,
            speech_level=_clamp(speech_level),
        )

    def _smooth_values(self, group: str, targets: dict[str, float], dt: float, rate: float) -> dict[str, float]:
        current = self._expression_values if group == "vrm" else self._custom_values if group == "custom" else self._arkit_values
        keys = set(current) | set(targets)
        updated = {
            key: _approach(current.get(key, 0.0), targets.get(key, 0.0), rate, dt)
            for key in keys
        }
        updated = {key: value for key, value in updated.items() if value > 0.001}
        if group == "vrm":
            self._expression_values = updated
        elif group == "custom":
            self._custom_values = updated
        else:
            self._arkit_values = updated
        return {key: _clamp(value) for key, value in updated.items()}

    def _neutral_frame(self) -> AvatarFrame:
        zero_vrm = {name: 0.0 for name in _VRM_PRESETS}
        return AvatarFrame(
            time=round(self._time, 4), state=self._state, emotion="neutral",
            reaction="", vrm_expressions=zero_vrm, custom_expressions={},
            arkit_blendshapes={}, look_at={"x": 0.0, "y": 0.0},
            head_rotation={"yaw": 0.0, "pitch": 0.0, "roll": 0.0},
            body_motion={"breath": 0.0, "lean": 0.0, "shoulder_sway": 0.0},
            speech_level=0.0,
        )


def _word_visemes(word: str) -> list[str]:
    """Approximate mouth-shape sequence from visible Arabic/Latin vowel letters.

    Word-boundary timestamps come from TTS. This lightweight phoneme heuristic
    only subdivides each real word interval; it is not claimed to be forced
    alignment or a phonemizer.
    """
    text = unicodedata.normalize("NFKC", str(word or "")).casefold()
    mapping = {
        "ا": "aa", "أ": "aa", "إ": "aa", "آ": "aa", "َ": "aa",
        "ي": "ee", "ى": "ee", "ئ": "ee", "ِ": "ih",
        "و": "ou", "ؤ": "ou", "ُ": "ou",
        "a": "aa", "e": "ee", "i": "ih", "y": "ee",
        "o": "oh", "u": "ou", "w": "ou",
    }
    sequence: list[str] = []
    for char in text:
        viseme = mapping.get(char)
        if viseme and (not sequence or sequence[-1] != viseme):
            sequence.append(viseme)
    # Most Arabic text is written without short-vowel marks. Give words with
    # no visible vowel a soft default opening instead of a permanently closed jaw.
    return sequence or ["aa"]


def build_viseme_timeline(word_boundaries: list[dict]) -> list[dict]:
    """Convert Edge TTS word/sentence boundaries to millisecond viseme events.

    Edge TTS offsets/durations are 100-nanosecond ticks. Each word interval is
    split across its vowel shapes, with a small overlap-free gap for consonants.
    SentenceBoundary is accepted as a coarse fallback for older edge-tts builds.
    """
    timeline: list[dict] = []
    for boundary in word_boundaries or []:
        try:
            start_ms = max(0.0, float(boundary.get("offset", 0)) / 10_000.0)
            duration_ms = max(20.0, float(boundary.get("duration", 0)) / 10_000.0)
            word = str(boundary.get("text", "")).strip()
        except (TypeError, ValueError, AttributeError):
            continue
        if not word:
            continue
        visemes = _word_visemes(word)
        slot = duration_ms / len(visemes)
        for index, viseme in enumerate(visemes):
            # Leave a little transition gap between shapes; the runtime eases
            # the weight at either edge to avoid abrupt jaw/viseme changes.
            slot_start = start_ms + index * slot
            timeline.append({
                "start_ms": round(slot_start + slot * 0.08, 2),
                "end_ms": round(slot_start + slot * 0.88, 2),
                "viseme": viseme,
                "text": word,
            })
    timeline.sort(key=lambda event: (event["start_ms"], event["end_ms"]))
    return timeline


def build_approximate_viseme_timeline(text: str, duration_ms: float) -> list[dict]:
    """Fallback timeline for local TTS backends that do not expose word timing."""
    words = [word for word in str(text or "").split() if any(ch.isalnum() or '\u0600' <= ch <= '\u06ff' for ch in word)]
    try:
        total_ms = max(0.0, float(duration_ms))
    except (TypeError, ValueError):
        return []
    if not words or total_ms <= 0.0:
        return []
    # Longer words receive proportionally more time; punctuation naturally
    # remains in the gap between words.
    weights = [max(1, len(word.strip(".,!?،؛:;؟")) ** 0.75) for word in words]
    total_weight = sum(weights) or 1.0
    boundaries: list[dict] = []
    cursor_ms = 0.0
    for word, weight in zip(words, weights):
        word_duration = total_ms * weight / total_weight
        boundaries.append({
            "offset": int(cursor_ms * 10_000),
            "duration": int(word_duration * 10_000),
            "text": word,
        })
        cursor_ms += word_duration
    return build_viseme_timeline(boundaries)


__all__ = ["AvatarFrame", "LunaAvatarBehaviorEngine", "build_viseme_timeline", "build_approximate_viseme_timeline"]
