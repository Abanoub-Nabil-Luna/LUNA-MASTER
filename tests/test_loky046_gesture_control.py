# -*- coding: utf-8 -*-
"""اختبارات LOKY-046 — التحكم بإيماءات اليد (بلا كاميرا ولا حزم ثقيلة).

الفحوص الحاكمة:
- الصدق: بلا اعتماديات = unavailable_needs_setup، كاميرا مرفوضة = error صريح.
- الهندسة: حالة الأصابع من 21 نقطة صحيحة مع أي دوران (بُعد عن الرسغ).
- التثبيت: الإيماءة تُطلق مرة واحدة بعد N إطارات، والاهتزاز لا يطلق شيئًا.
- الحقن: حلقة كاملة بمصدر إطارات و mediapipe وهميين — بدون تثبيت الحزم.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
VISION = REPO / "modules" / "vision"
for p in (str(REPO), str(VISION)):
    if p not in sys.path:
        sys.path.insert(0, p)

import loky_gesture_control as lgc  # noqa: E402

HAND_OPEN = [{"x":0,"y":0},{"x":0.04,"y":-0.03},{"x":0.10,"y":-0.10},{"x":0.20,"y":-0.19},{"x":0.32,"y":-0.26},{"x":0.10,"y":-0.30},{"x":0.11,"y":-0.45},{"x":0.115,"y":-0.58},{"x":0.12,"y":-0.70},{"x":0.13,"y":-0.32},{"x":0.14,"y":-0.50},{"x":0.145,"y":-0.64},{"x":0.15,"y":-0.77},{"x":0.16,"y":-0.31},{"x":0.17,"y":-0.47},{"x":0.175,"y":-0.59},{"x":0.18,"y":-0.71},{"x":0.19,"y":-0.27},{"x":0.20,"y":-0.39},{"x":0.205,"y":-0.48},{"x":0.21,"y":-0.56}]
HAND_FIST = [{"x":0,"y":0},{"x":0.05,"y":-0.03},{"x":0.09,"y":-0.07},{"x":0.09,"y":-0.13},{"x":0.06,"y":-0.19},{"x":0.10,"y":-0.30},{"x":0.105,"y":-0.44},{"x":0.09,"y":-0.37},{"x":0.08,"y":-0.28},{"x":0.13,"y":-0.32},{"x":0.135,"y":-0.47},{"x":0.12,"y":-0.39},{"x":0.11,"y":-0.29},{"x":0.16,"y":-0.31},{"x":0.165,"y":-0.45},{"x":0.15,"y":-0.37},{"x":0.145,"y":-0.28},{"x":0.19,"y":-0.27},{"x":0.195,"y":-0.37},{"x":0.185,"y":-0.30},{"x":0.18,"y":-0.24}]
HAND_PEACE = [{"x":0,"y":0},{"x":0.05,"y":-0.02},{"x":0.09,"y":-0.06},{"x":0.07,"y":-0.11},{"x":0.05,"y":-0.16},{"x":0.10,"y":-0.30},{"x":0.11,"y":-0.45},{"x":0.115,"y":-0.58},{"x":0.12,"y":-0.70},{"x":0.13,"y":-0.32},{"x":0.14,"y":-0.50},{"x":0.145,"y":-0.64},{"x":0.15,"y":-0.77},{"x":0.16,"y":-0.31},{"x":0.165,"y":-0.44},{"x":0.15,"y":-0.36},{"x":0.14,"y":-0.28},{"x":0.19,"y":-0.27},{"x":0.19,"y":-0.37},{"x":0.175,"y":-0.30},{"x":0.165,"y":-0.24}]
HAND_POINT = [{"x":0,"y":0},{"x":0.05,"y":-0.02},{"x":0.09,"y":-0.06},{"x":0.075,"y":-0.11},{"x":0.055,"y":-0.16},{"x":0.10,"y":-0.30},{"x":0.11,"y":-0.45},{"x":0.115,"y":-0.58},{"x":0.12,"y":-0.70},{"x":0.13,"y":-0.32},{"x":0.14,"y":-0.47},{"x":0.125,"y":-0.39},{"x":0.115,"y":-0.30},{"x":0.16,"y":-0.31},{"x":0.165,"y":-0.44},{"x":0.15,"y":-0.36},{"x":0.145,"y":-0.28},{"x":0.19,"y":-0.27},{"x":0.195,"y":-0.37},{"x":0.18,"y":-0.30},{"x":0.17,"y":-0.23}]
HAND_THUMB = [{"x":0,"y":0},{"x":0.05,"y":-0.03},{"x":0.12,"y":-0.09},{"x":0.22,"y":-0.17},{"x":0.35,"y":-0.25},{"x":0.10,"y":-0.30},{"x":0.105,"y":-0.44},{"x":0.09,"y":-0.37},{"x":0.08,"y":-0.28},{"x":0.13,"y":-0.32},{"x":0.135,"y":-0.47},{"x":0.12,"y":-0.39},{"x":0.11,"y":-0.29},{"x":0.16,"y":-0.31},{"x":0.165,"y":-0.44},{"x":0.15,"y":-0.36},{"x":0.145,"y":-0.28},{"x":0.19,"y":-0.27},{"x":0.195,"y":-0.37},{"x":0.185,"y":-0.30},{"x":0.18,"y":-0.24}]


# ---------------------------------------------------------------- الهوية والصدق
def test_feature_identity():
    assert lgc.FEATURE_ID == "LOKY-046"
    assert lgc.FEATURE_NAME == "التحكم بإيماءات اليد"
    assert "LOKY-046" in (lgc.__doc__ or "")


def test_deps_report_is_boolean_dict():
    deps = lgc.deps_available(lambda: None, lambda: None)
    assert deps == {"mediapipe": False, "cv2": False}
    deps2 = lgc.deps_available(lambda: object, lambda: object)
    assert deps2 == {"mediapipe": True, "cv2": True}


def test_analyze_without_deps_returns_setup_guide():
    out = lgc.analyze_camera(
        mediapipe_loader=lambda: None,
        cv2_loader=lambda: None,
        env={},
    )
    assert out["status"] == "unavailable_needs_setup"
    assert any("mediapipe" in s for s in out["setup"])
    assert out["gestures_fired"] == []


# ---------------------------------------------------------------- الهندسة
def test_finger_states_open_palm():
    states = lgc.finger_states(HAND_OPEN)
    assert all(states.values()), states


def test_finger_states_fist():
    states = lgc.finger_states(HAND_FIST)
    assert not any(states.values()), states


def test_finger_states_rotated_hand_matches_distance_logic():
    # يد مفتوحة مدارة 90 درجة: البُعد عن الرسغ يظل صحيحًا
    rotated = [{"x": p["y"], "y": -p["x"]} for p in HAND_OPEN]
    assert all(lgc.finger_states(rotated).values())


def test_classify_gesture_known_set():
    assert lgc.classify_gesture(lgc.finger_states(HAND_OPEN)) == lgc.GESTURE_OPEN_PALM
    assert lgc.classify_gesture(lgc.finger_states(HAND_FIST)) == lgc.GESTURE_FIST
    assert lgc.classify_gesture(lgc.finger_states(HAND_PEACE)) == lgc.GESTURE_PEACE
    assert lgc.classify_gesture(lgc.finger_states(HAND_POINT)) == lgc.GESTURE_POINT
    assert lgc.classify_gesture(lgc.finger_states(HAND_THUMB)) == lgc.GESTURE_THUMB
    assert lgc.classify_gesture({"thumb": True, "index": False, "middle": True, "ring": False, "pinky": False}) == lgc.GESTURE_UNKNOWN


# ---------------------------------------------------------------- التثبيت ضد الاهتزاز
def test_stabilizer_fires_once_after_required_frames():
    st = lgc.GestureStabilizer(required_frames=3)
    assert st.update(lgc.GESTURE_OPEN_PALM) is None
    assert st.update(lgc.GESTURE_OPEN_PALM) is None
    assert st.update(lgc.GESTURE_OPEN_PALM) == lgc.GESTURE_OPEN_PALM
    assert st.update(lgc.GESTURE_OPEN_PALM) is None  # مرة واحدة فقط


def test_stabilizer_ignores_flicker():
    st = lgc.GestureStabilizer(required_frames=3)
    seq = ["قبضة", lgc.GESTURE_OPEN_PALM, "قبضة", lgc.GESTURE_OPEN_PALM, "قبضة"]
    assert all(st.update(g) is None for g in seq)


def test_stabilizer_never_fires_unknown():
    st = lgc.GestureStabilizer(required_frames=2)
    for _ in range(5):
        assert st.update(lgc.GESTURE_UNKNOWN) is None


# ---------------------------------------------------------------- الحقن: حلقة كاملة
class FakeHands:
    frames_results: list = []

    def __init__(self, *args, **kwargs):
        self.frames_results = list(FakeHands.frames_results)

    def process(self, frame):
        return self.frames_results.pop(0) if self.frames_results else {}


class FakeMP:
    class solutions:
        class hands:
            Hands = FakeHands


class FakeCapture:
    def __init__(self, n):
        self.n = n
        self.released = False

    def read(self):
        if self.n <= 0:
            return (False, None)
        self.n -= 1
        return (True, "FRAME")

    def release(self):
        self.released = True


def run_fake_session(open_frames, stable=3, max_frames=None, callback=None):
    frames_results = [{"multi_hand_landmarks": [HAND_OPEN]} for _ in range(open_frames)]
    frames_results.append({"multi_hand_landmarks": []})
    FakeHands.frames_results = frames_results
    mp_loader = lambda: FakeMP  # noqa: E731
    cv2_loader = lambda: object  # noqa: E731 — بلا cvtColor: الإطارات الوهمية جاهزة
    capture_factory = lambda index: FakeCapture(open_frames + 1)  # noqa: E731
    return lgc.analyze_camera(
        callback,
        capture_factory=capture_factory,
        mediapipe_loader=mp_loader,
        cv2_loader=cv2_loader,
        max_frames=max_frames,
        env={"LOKY_GESTURE_STABLE_FRAMES": str(stable)},
    )


def test_full_loop_fires_stable_gesture_once():
    fired = []
    out = run_fake_session(open_frames=5, stable=3, callback=fired.append)
    assert out["status"] == "ok"
    assert fired == [lgc.GESTURE_OPEN_PALM]
    assert out["gestures_fired"] == [lgc.GESTURE_OPEN_PALM]


def test_full_loop_unstable_gesture_fires_nothing():
    out = run_fake_session(open_frames=2, stable=3)
    assert out["status"] == "ok"
    assert out["gestures_fired"] == []


def test_camera_denied_is_honest_error():
    class Locked:
        def read(self):
            return (False, None)

    out = lgc.analyze_camera(
        capture_factory=lambda index: Locked(),
        mediapipe_loader=lambda: FakeMP,
        cv2_loader=lambda: object,
        env={},
    )
    assert out["status"] == "error_camera_unavailable"
    assert "الكاميرا" in out["error"]


def test_callback_failure_is_reported_not_swallowed():
    def boom(gesture):
        raise RuntimeError("تعذر تنفيذ الإجراء")

    out = run_fake_session(open_frames=5, stable=3, callback=boom)
    assert out["status"] == "error_callback_failed"
    assert "تعذر تنفيذ الإجراء" in out["error"]
