# -*- coding: utf-8 -*-
"""كشف نهاية الدور في الصوت (End-of-Turn) — نمط smart-turn من pipecat (BSD-2).

القواعد:
- إيقاف افتراضي: بدون LOKY_TURN_DETECTION=smart يبقى سلوك التقسيم الحالي كما هو.
- لا تنزيل أوزان: يتطلب LOKY_SMART_TURN_MODEL_PATH إلى ملف ONNX محلي.
- الفشل مفتوح للسلوك الحالي: أي خطأ = إغلاق الجملة كما كان قبل هذه الميزة.
- بديل خفيف بلا نموذج: إشارات إجرائية (نسبة الكلام داخل الجملة) بدون أي اعتماديات.
"""
from __future__ import annotations

import os


class TurnDetectionError(RuntimeError):
    """خطأ في كشف نهاية الدور."""


def mode() -> str:
    """الوضع الحالي: 'off' أو 'smart'."""
    value = os.getenv('LOKY_TURN_DETECTION', '').strip().lower()
    return 'smart' if value in {'smart', '1', 'true', 'yes'} else 'off'


def _model_path() -> str:
    return os.getenv('LOKY_SMART_TURN_MODEL_PATH', '').strip()


def _voiced_ratio(frames: list, off_level: float = 0.004) -> float:
    """نسبة الفريمات الصوتية في آخر 30 فريمًا — إشارة إجرائية بسيطة."""
    if not frames:
        return 0.0
    tail = frames[-30:]
    voiced = 0
    for f in tail:
        try:
            n = len(f)
            if not n:
                continue
            rms = (sum(float(x) * float(x) for x in f) / n) ** 0.5
            if rms >= off_level:
                voiced += 1
        except Exception:
            continue
    return voiced / max(1, len(tail))


def should_close_utterance(frames: list, end_frames: int, silence_frames: int = 0) -> bool:
    """هل ينبغي إغلاق الجملة الآن؟ (True = السلوك الافتراضي الحالي)

    frames: فريمات 20ms المجمعة للجملة. end_frames: حد السكوت الحالي.
    """
    if mode() != 'smart':
        return True
    # سكوت طويل (3 أضعاف الحد) = نهاية مؤكدة بلا نموذج.
    if silence_frames and end_frames and silence_frames >= end_frames * 3:
        return True
    path = _model_path()
    if not path or not os.path.isfile(path):
        # بلا نموذج: إشارة إجرائية — كلام نشط حتى قرب نهاية الجملة = استمر استماعًا.
        ratio = _voiced_ratio(frames)
        return not (silence_frames and end_frames and silence_frames < end_frames * 2
                    and ratio > 0.5)
    try:
        import numpy as np
        import onnxruntime as ort  # noqa: F401

        import loky_audio_features  # type: ignore  # اختياري: لو غاب نبني المدخل يدويًا
        features = loky_audio_features.build_features(frames)
    except ImportError:
        try:
            import numpy as np
            if not frames:
                return True
            audio = np.concatenate([np.asarray(f, dtype='float32').reshape(-1) for f in frames])
            if audio.size == 0:
                return True
            # يتطلب نموذج smart-turn صيغة المدخل 80-bank mel — خارج نطاق هذا الجسر
            # بدون ملف الميزات الاختياري؛ نُغلق بالسلوك الحالي بدل مخاطرة خطأ.
            return True
        except Exception:
            return True
    except Exception:
        return True
    try:
        sess = ort.InferenceSession(path, providers=['CPUExecutionProvider'])
        prob = float(sess.run(None, {sess.get_inputs()[0].name: features})[0].ravel()[0])
        return prob >= 0.5
    except Exception:
        return True
