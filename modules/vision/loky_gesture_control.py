"""Catalog feature: LOKY-046 (التحكم بإيماءات اليد).

تحكم بالإيماءات عبر الكاميرا باستخدام MediaPipe (Apache-2.0) باعتمادية
اختيارية وتحميل مؤجل. المنطق الهندسي (حساب حالة الأصابع وتصنيف الإيماءة
وتثبيتها ضد الاهتزاز) Python خالص مُختبَر — يعمل بدون تثبيت MediaPipe.

قاعدة الصدق في هذا المحرك:
- بدون الحزم الاختيارية أو الكاميرا: حالة unavailable_needs_setup أو
  error_camera_unavailable مع دليل واضح — لا نتائج وهمية ولا ادعاء رؤية.
- الصور تبقى على الجهاز بالكامل: لا يخرج أي إطار كاميرا من الجهاز.
- الوحدة لا تنفذ أي إجراء نظام بنفسها: الإيماءات المستقرة تُسلَّم لـ callback
  يوفره التطبيق (الربط بمجرى الأوامر قرار المالك في خطوة لاحقة).

الإعداد الموثق (مرة واحدة):
1) python -m pip install mediapipe opencv-python  (قسم الرؤية في requirements-optional.txt)
2) البيئات: LOKY_GESTURE_CAMERA_INDEX (افتراضي 0)، LOKY_GESTURE_STABLE_FRAMES (افتراضي 3).
"""
from __future__ import annotations

import os
from pathlib import Path

FEATURE_ID = "LOKY-046"
FEATURE_NAME = "التحكم بإيماءات اليد"

# الإيماءات المعتمدة على حالة الأصابع الخمس (thumb, index, middle, ring, pinky).
GESTURE_OPEN_PALM = "كف مفتوح"
GESTURE_FIST = "قبضة"
GESTURE_PEACE = "إشارة سلام"
GESTURE_THUMB = "إبهام مرفوع"
GESTURE_POINT = "إشارة سبابة"
GESTURE_UNKNOWN = "غير معروف"

# خرائط افتراضية من الإيماءة إلى مُعرّف إجراء — التنفيذ يتم عبر callback فقط.
DEFAULT_GESTURE_ACTIONS = {
    GESTURE_OPEN_PALM: "listen_start",
    GESTURE_FIST: "listen_stop",
    GESTURE_PEACE: "confirm",
    GESTURE_THUMB: "approve",
    GESTURE_POINT: "select",
}

SETUP_GUIDE = [
    "1) python -m pip install -r requirements-optional.txt (قسم الرؤية: mediapipe + opencv).",
    "2) امنح التطبيق إذن الكاميرا من إعدادات Windows الخصوصية.",
    "3) اختياري: LOKY_GESTURE_CAMERA_INDEX لاختيار كاميرا أخرى، وLOKY_GESTURE_STABLE_FRAMES لضبط التثبيت.",
]

# مفاصل MediaPipe Hands (21 نقطة): الرسغ 0، أطراف: إبهام 4، سبابة 8، وسطى 12،
# بنصر 16، خنصر 20؛ المفاصل الوسطى: 6، 10، 14، 18؛ قاعدة السبابة 5.
FINGER_JOINTS = {
    "index": (8, 6),
    "middle": (12, 10),
    "ring": (16, 14),
    "pinky": (20, 18),
}


def _dist(a, b) -> float:
    return ((a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2) ** 0.5


def finger_states(landmarks) -> dict:
    """حالة الأصابع الخمس من 21 نقطة — بالبعد عن الرسغ، صحيح مع أي دوران."""
    wrist = landmarks[0]
    states = {}
    for name, (tip, pip) in FINGER_JOINTS.items():
        states[name] = _dist(landmarks[tip], wrist) > _dist(landmarks[pip], wrist)
    # الإبهام: بُعد طرفه عن قاعدة السبابة أكبر من بُعد مفصله الوسطاني عنها.
    states["thumb"] = _dist(landmarks[4], landmarks[5]) > _dist(landmarks[2], landmarks[5])
    return states


def classify_gesture(states) -> str:
    """تصنيف الإيماءة من حالة الأصابع — تسمية صادقة بلا ادعاء اتجاه الإبهام."""
    values = list(states.values())
    if all(values):
        return GESTURE_OPEN_PALM
    if not any(values):
        return GESTURE_FIST
    if states.get("thumb") and not any(v for k, v in states.items() if k != "thumb"):
        # ملاحظة أمانة: كشف الاتجاه الحقيقي (لأعلى/لأسفل) يحتاج إحداثيات صورة —
        # التسمية هنا لوجود الإبهام وحده فقط.
        return GESTURE_THUMB
    if states.get("index") and states.get("middle") and not (
        states.get("ring") or states.get("pinky") or states.get("thumb")
    ):
        return GESTURE_PEACE
    if states.get("index") and not any(
        v for k, v in states.items() if k != "index"
    ):
        return GESTURE_POINT
    return GESTURE_UNKNOWN


class GestureStabilizer:
    """يثبت الإيماءة ضد الاهتزاز: تُطلق مرة واحدة بعد N إطارات متتالية متطابقة."""

    def __init__(self, required_frames: int = 3):
        self.required_frames = max(1, int(required_frames))
        self._current = None
        self._count = 0
        self._fired = False

    def update(self, gesture) -> str | None:
        if gesture != self._current:
            self._current = gesture
            self._count = 1
            self._fired = False
            return None
        if self._fired:
            return None
        self._count += 1
        if self._count >= self.required_frames and gesture not in (None, GESTURE_UNKNOWN):
            self._fired = True
            return gesture
        return None


def process_hand_results(results, stabilizer=None) -> list:
    """تحويل نتائج MediaPipe Hands إلى إيماءات مصنفة لكل يد ظاهرة."""
    if not results:
        return []
    hands = results.get("multi_hand_landmarks") or []
    gestures = []
    for landmarks in hands:
        if not landmarks:
            continue
        gestures.append(classify_gesture(finger_states(landmarks)))
    if stabilizer is not None and gestures:
        fired = None
        for g in gestures:  # أول إيماءة مستقرة تُطلق فقط
            fired = stabilizer.update(g)
            if fired:
                break
        return [fired] if fired else []
    return gestures


def _load_mediapipe():
    """تحميل مؤجل لـ mediapipe — يعيد None إذا لم تكن الحزمة مثبتة."""
    try:
        import mediapipe  # type: ignore
        return mediapipe
    except Exception:
        return None


def _load_cv2():
    """تحميل مؤجل لـ opencv — يعيد None إذا لم تكن الحزمة مثبتة."""
    try:
        import cv2  # type: ignore
        return cv2
    except Exception:
        return None


def deps_available(mediapipe_loader=None, cv2_loader=None) -> dict:
    """تقرير صادق عن توفر الاعتماديات الاختيارية."""
    mediapipe_loader = mediapipe_loader or _load_mediapipe
    cv2_loader = cv2_loader or _load_cv2
    result = {}
    for name, loader in (("mediapipe", mediapipe_loader), ("cv2", cv2_loader)):
        try:
            result[name] = loader() is not None
        except Exception:
            result[name] = False
    return result


def analyze_camera(
    callback=None,
    *,
    capture_factory=None,
    mediapipe_loader=None,
    cv2_loader=None,
    max_frames=None,
    env=None,
) -> dict:
    """حلقة التعرف الحية: كاميرا → إيماءات مستقرة → callback (تنفيذ التطبيق).

    حالات صادقة:
    - unavailable_needs_setup: mediapipe/opencv غير مثبتين — مع دليل الإعداد.
    - error_camera_unavailable: تعذر فتح الكاميرا (مشغولة أو ممنوعة).
    - ok: انتهت الجلسة (بحد max_frames أو إشارة إيقاف) مع ملخص الإيماءات.
    capture_factory تسمح بحقن مصدر إطارات وهمي في الاختبارات بدل الكاميرا.
    """
    env = dict(os.environ if env is None else env)
    deps = deps_available(mediapipe_loader, cv2_loader)
    if not deps["mediapipe"] or not deps["cv2"]:
        return {
            "status": "unavailable_needs_setup",
            "feature": FEATURE_ID,
            "deps": deps,
            "setup": SETUP_GUIDE,
            "gestures_fired": [],
        }

    mp = mediapipe_loader() if mediapipe_loader else _load_mediapipe()
    cv2 = cv2_loader() if cv2_loader else _load_cv2()
    index = int(str(env.get("LOKY_GESTURE_CAMERA_INDEX", "0")).strip() or 0)
    stable_frames = int(str(env.get("LOKY_GESTURE_STABLE_FRAMES", "3")).strip() or 3)

    capture = capture_factory(index) if capture_factory else cv2.VideoCapture(index)
    hands = mp.solutions.hands.Hands(static_image_mode=False, max_num_hands=2)
    stabilizer = GestureStabilizer(stable_frames)
    fired: list = []
    frames = 0
    running = True
    try:
        while running:
            ok, frame = capture.read()
            if not ok:
                if frames == 0:
                    return {
                        "status": "error_camera_unavailable",
                        "feature": FEATURE_ID,
                        "error": "تعذر فتح الكاميرا " + str(index) + " — قد تكون مشغولة أو محجوبة بإعدادات الخصوصية.",
                        "gestures_fired": [],
                    }
                break
            frames += 1
            if cv2 is not None and hasattr(cv2, "cvtColor"):
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            else:  # مصدر محقون جاهز بألوان صحيحة
                rgb = frame
            results = hands.process(rgb)
            for gesture in process_hand_results(results, stabilizer=stabilizer):
                fired.append(gesture)
                if callback is not None:
                    try:
                        callback(gesture)
                    except Exception as exc:  # noqa: BLE001 — خطأ التطبيق يُرحَّل بأمانة
                        return {
                            "status": "error_callback_failed",
                            "feature": FEATURE_ID,
                            "error": str(exc),
                            "gestures_fired": fired,
                            "frames": frames,
                        }
            if max_frames is not None and frames >= int(max_frames):
                running = False
    finally:
        release = getattr(capture, "release", None)
        if release:
            release()

    return {
        "status": "ok",
        "feature": FEATURE_ID,
        "frames": frames,
        "gestures_fired": fired,
        "mapping_hint": DEFAULT_GESTURE_ACTIONS,
    }


__all__ = [
    "DEFAULT_GESTURE_ACTIONS",
    "FEATURE_ID",
    "FEATURE_NAME",
    "GESTURE_FIST",
    "GESTURE_OPEN_PALM",
    "GESTURE_PEACE",
    "GESTURE_POINT",
    "GESTURE_THUMB",
    "GESTURE_UNKNOWN",
    "GestureStabilizer",
    "SETUP_GUIDE",
    "analyze_camera",
    "classify_gesture",
    "deps_available",
    "finger_states",
    "process_hand_results",
]
