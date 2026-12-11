# -*- coding: utf-8 -*-
"""أرضية ضوضاء تكيفية وبوابة طاقة للصوت — نمط Platypus (MIT) بدون أي اعتماديات.

مُستخدَمة في كلمة التنشيط (lok_wake_word.py) وقابلة لإعادة الاستخدام في أي خط
استماع محلي: النوافذ الصامتة تُرفض قبل أي عمل ASR، والكلام لا يتقطّع بين
إطارين بفضل hysteresis.
"""
from __future__ import annotations


class AdaptiveNoiseGate:
    """أرضية ضوضاء تتعلم هدوء الغرفة تدريجيًا مع hysteresis للدخول/الخروج.

    - يتكيّف مع السكون بمعامل smoothing صغير فلا يعلو الأرضية أثناء الكلام.
    - hard_floor يرفض الصمت المطلق قبل أي حساب.
    - الدخول في حالة الكلام يتطلب تجاوز الأرضية بنسبة ratio، والخروج
      يتطلب النزول تحت نسبة أخف (release_ratio) — فيمنع الارتعاش.
    """

    def __init__(self, ratio: float = 2.2, smoothing: float = 0.05,
                 hard_floor: float = 0.010, release_ratio: float = 1.3):
        self.ratio = float(ratio)
        self.smoothing = float(smoothing)
        self.hard_floor = float(hard_floor)
        self.release_ratio = float(release_ratio)
        self.floor = None
        self.speaking = False

    def is_speech(self, rms: float) -> bool:
        rms = float(rms)
        if self.floor is None:
            self.floor = rms
        elif not (self.speaking and rms > self.floor):
            self.floor += self.smoothing * (rms - self.floor)
        if rms < self.hard_floor:
            self.speaking = False
            return False
        if not self.speaking and rms >= self.floor * self.ratio:
            self.speaking = True
        elif self.speaking and rms < self.floor * self.release_ratio:
            self.speaking = False
        return self.speaking
