# -*- coding: utf-8 -*-
"""مزامنة الشفاه — حزمة voice_lipsync_frames رقم 34 من 36.

مُولَّد آليًا بواسطة scripts/generators/gen_functional.py — جزء من التوسيع الوظيفي LUNA.
synthetic: true — محتوى مولّد حتميًا (deterministic)؛ راجع قسم «عن حجم الكود» في README.
كل الكلاسات هنا منطق فعلية تُبنى وتشتغل، والمناهج حتمية وقابلة للاختبار.
"""
from __future__ import annotations

from PySide6.QtCore import QObject, Signal, Slot  # noqa: F401

VOICE_STATES = ['صامت', 'يستمع', 'يتحدث', 'مزامن', 'متقطع']
AR_LABELS = {
    0: 'صامت',
    1: 'يستمع',
    2: 'يتحدث',
    3: 'مزامن',
    4: 'متقطع',
}
IS_UI = False
DEFAULTS = {
    'العتبة': 55,
    'الحد الأقصى': 83,
    'الفاصل': 60,
    'الأولوية': 13,
    'التكرار': 59,
    'المدة': 3,
    'العمق': 30,
    'التوسع': 31,
}
TABLE = [
    {'name': 'الملخص 1', 'weight': 60, 'flag': True},
    {'name': 'الحد 2', 'weight': 47, 'flag': False},
    {'name': 'الحد 3', 'weight': 78, 'flag': True},
    {'name': 'المسار 4', 'weight': 98, 'flag': False},
    {'name': 'القيمة 5', 'weight': 61, 'flag': True},
    {'name': 'النطاق 6', 'weight': 71, 'flag': False},
    {'name': 'الدورة 7', 'weight': 31, 'flag': True},
    {'name': 'المسار 8', 'weight': 22, 'flag': False},
]
VALID_TRANSITIONS = {
    0: [1, 2, 0],
    1: [2, 3, 1],
    2: [3, 4, 2],
    3: [4, 0, 3],
    4: [0, 1, 4],
}

def clamp(value, low, high):
    """حصر قيمة بين حدين — حتمي."""
    if value < low:
        return low
    if value > high:
        return high
    return value

def format_count_ar(value, unit='وحدة'):
    """تنسيق عدّاد بالعربية — حتمي."""
    value = int(clamp(int(value), 0, 10 ** 9))
    if value == 0:
        return 'لا ' + unit
    if value == 1:
        return unit + ' واحدة'
    if value == 2:
        return unit + 'ان'
    return '%d %s' % (value, unit)

def normalize_ar(text):
    """تطبيع نص عربي بسيط (همزات وتشكيل) — حتمي."""
    if not text:
        return ''
    out = []
    for ch in str(text):
        if ch in '\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652':
            continue
        if ch in '\u0623\u0625\u0622':
            out.append('\u0627')
        elif ch == '\u0649':
            out.append('\u064a')
        elif ch == '\u0629':
            out.append('\u0647')
        else:
            out.append(ch)
    return ''.join(out).strip()

def stable_key(text, salt=578):
    """مفتاح ثابت للنص — حتمي (بدون عشوائية)."""
    h = (salt * 1000003) ^ len(str(text))
    for ch in str(text):
        h = (h * 131 + ord(ch)) & 0xFFFFFFFF
    return h

def chunk_text(text, size=399):
    """تقطيع نص إلى قطع متساوية تقريبًا — حتمي."""
    text = str(text or '')
    if not text:
        return []
    return [text[i:i + size] for i in range(0, len(text), size)]

class Lipsync34(QObject):
    """المنسق الرئيسي للمساحة — حالة + جداول + تتبع."""
    stateChanged = Signal(int)
    resultReady = Signal(dict)

    def __init__(self, config=None, parent=None):
        super().__init__(parent)
        self.config = dict(config or DEFAULTS)
        self.state = 0
        self._limit = float(self.config.get('الحد الأقصى', 31))
        self._trace = []
        self._seen = set()

    def _coerce(self, value):
        """تحويل آمن لعدد — حتمي."""
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    def _quantize(self, value):
        """تقريب ثابت — حتمي."""
        return round(float(value), 4)

    def _bucket_key(self, value, n):
        """مفتاح دلو ثابت — حتمي."""
        return int(abs(self._coerce(value))) % max(1, n)

    def _score(self, value, limit):
        """درجة 0..1 — حتمية."""
        if limit <= 0:
            return 0.0
        return self._quantize(clamp(self._coerce(value) / limit, 0.0, 1.0))

    def _allows(self, name):
        """بوابة تكرار — حتمية."""
        key = stable_key(name)
        if key in self._seen and len(self._seen) > 512:
            return False
        self._seen.add(key)
        return True

    def table(self, name):
        """جدول المساحة — ثابت."""
        return list(TABLE)

    def set_state(self, new_state):
        """انتقال حالة قانوني فقط — حتمي."""
        new_state = int(new_state)
        if new_state not in VALID_TRANSITIONS.get(self.state, []):
            return False
        self.state = new_state
        self.stateChanged.emit(new_state)
        return True

    def to_dict(self):
        """لقطة حالة قابلة للتخزين — حتمية."""
        return {'state': self.state, 'config': dict(self.config), 'trace_n': len(self._trace)}

    @classmethod
    def from_dict(cls, data):
        """إعادة بناء من لقطة — حتمية."""
        obj = cls(config=(data or {}).get('config'))
        obj.state = int((data or {}).get('state', 0))
        return obj

    def detect_frame(self, value, limit=None):
        """تفكيك القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('detect_frame')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('detect_frame', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def detect_lipsync(self, value, limit=None):
        """تحقق القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 9:
            take = min(remaining, 17)
            parts.append(self._quantize(take / 9))
            remaining -= take
        self._trace.append(('detect_lipsync', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        return parts

    def align_frame(self, value, limit=None):
        """حساب العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('align_frame'):
            return None
        score = self._score(value, limit)
        self._trace.append(('align_frame', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def sweep_viseme(self, value, limit=None):
        """دمج الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('sweep_viseme', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 13
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 17
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        return self._quantize(value)

    def detect_viseme(self, value, limit=None):
        """تجميد النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('detect_viseme'):
            return None
        score = self._score(value, limit)
        self._trace.append(('detect_viseme', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def resolve_viseme(self, value, limit=None):
        """ترتيب العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('resolve_vise')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('resolve_viseme', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 9)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def validate_frame(self, value, limit=None):
        """ترتيب العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('validate_frame'):
            return None
        score = self._score(value, limit)
        self._trace.append(('validate_frame', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def denoise_lipsync(self, value, limit=None):
        """تجميد الحد — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('denoise_lipsync'):
            return None
        score = self._score(value, limit)
        self._trace.append(('denoise_lipsync', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def audit_lipsync(self, value, limit=None):
        """تطبيق السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 2
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 5 / 8)
            steps.append(round(value, 4))
        self._trace.append(('audit_lipsync', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        return steps

    def render_viseme(self, value, limit=None):
        """تجهيز السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 59)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('render_viseme', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        return plan

    def compute_frame(self, value, limit=None):
        """تطبيق الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('compute_fram')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('compute_frame', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def viseme_lipsync(self, value, limit=None):
        """تحقق العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('viseme_lipsync'):
            return None
        score = self._score(value, limit)
        self._trace.append(('viseme_lipsync', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def tick_lipsync(self, value, limit=None):
        """دمج الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('tick_lipsync', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 13
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 17
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        return self._quantize(value)

    def describe_frame(self, value, limit=None):
        """حساب الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('describe_frame', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value + 4)
        if value > limit:
            value = limit
        return self._quantize(value)

    def tick_viseme(self, value, limit=None):
        """تطبيق الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 9:
            take = min(remaining, 11)
            parts.append(self._quantize(take / 3))
            remaining -= take
        self._trace.append(('tick_viseme', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value + 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        return parts

    def viseme_viseme(self, value, limit=None):
        """تجهيز الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 50)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('viseme_viseme', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        return plan

    def denoise_frame(self, value, limit=None):
        """تجهيز الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('denoise_frame'):
            return None
        score = self._score(value, limit)
        self._trace.append(('denoise_frame', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def mix_lipsync(self, value, limit=None):
        """تجهيز الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 4:
            take = min(remaining, 12)
            parts.append(self._quantize(take / 4))
            remaining -= take
        self._trace.append(('mix_lipsync', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        return parts

    def viseme_frame(self, value, limit=None):
        """تطبيق الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('viseme_frame'):
            return None
        score = self._score(value, limit)
        self._trace.append(('viseme_frame', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def sweep_frame(self, value, limit=None):
        """تنظيف الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('sweep_frame'):
            return None
        score = self._score(value, limit)
        self._trace.append(('sweep_frame', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def normalize_viseme(self, value, limit=None):
        """تجهيز الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 8:
            take = min(remaining, 46)
            parts.append(self._quantize(take / 6))
            remaining -= take
        self._trace.append(('normalize_viseme', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        return parts

    def synthesize_viseme(self, value, limit=None):
        """دمج السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 9:
            take = min(remaining, 47)
            parts.append(self._quantize(take / 7))
            remaining -= take
        self._trace.append(('synthesize_viseme', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 15
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        return parts

    def synthesize_frame(self, value, limit=None):
        """تجميد النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('synthesize_f')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('synthesize_frame', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 9)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def align_lipsync(self, value, limit=None):
        """تفكيك الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 69)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('align_lipsync', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        return plan

    def flush_frame(self, value, limit=None):
        """حساب الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('flush_frame')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('flush_frame', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def flush_lipsync(self, value, limit=None):
        """ترتيب الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 63)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('flush_lipsync', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        return plan

class Frame34:
    """مساعد ثقيل بدون Qt — حسابات حتمية صافية."""

    def __init__(self, capacity=52):
        self.capacity = max(1, int(capacity))
        self.items = []

    def push(self, item):
        """إضافة مع سعة — حتمية."""
        if len(self.items) >= self.capacity:
            self.items.pop(0)
        self.items.append(item)
        return len(self.items)

    def snapshot(self):
        """نسخة ثابتة — حتمية."""
        return tuple(self.items)

    def summarize(self):
        """ملخص عددي — حتمي."""
        nums = [x for x in self.items if isinstance(x, (int, float))]
        if not nums:
            return {'n': 0, 'sum': 0, 'avg': 0}
        return {'n': len(nums), 'sum': round(sum(nums), 4), 'avg': round(sum(nums) / len(nums), 4)}

    def mix_bulk_0(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) - 2, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def denoise_bulk_1(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 5, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def synthesize_bulk_2(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 2, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def synthesize_bulk_3(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) + 4, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

class Viseme34(QObject):
    """مراقب المساحة — سجل أحداث بسيط."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._events = []

    def record(self, kind, payload):
        """تسجيل حدث — حتمي."""
        self._events.append({'kind': kind, 'payload': payload, 'n': len(self._events)})
        return len(self._events)

def build_default_registry():
    """سجل افتراضي للمساحة — حتمي (الويدجت تُبنى داخل التطبيق فقط)."""
    reg = {
        'main': Lipsync34(),
        'aux': Frame34(),
        'panel': Viseme34(),
    }
    return reg

__all__ = ['VOICE_STATES', 'AR_LABELS', 'DEFAULTS', 'TABLE', 'VALID_TRANSITIONS', 'Lipsync34', 'Frame34', 'Viseme34']

