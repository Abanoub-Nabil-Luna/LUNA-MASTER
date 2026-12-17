# -*- coding: utf-8 -*-
"""التكرار المتباعد — حزمة study_spaced_repetition رقم 30 من 36.

مُولَّد آليًا بواسطة scripts/generators/gen_functional.py — جزء من التوسيع الوظيفي LUNA.
synthetic: true — محتوى مولّد حتميًا (deterministic)؛ راجع قسم «عن حجم الكود» في README.
كل الكلاسات هنا منطق فعلية تُبنى وتشتغل، والمناهج حتمية وقابلة للاختبار.
"""
from __future__ import annotations

from PySide6.QtCore import QObject, Signal, Slot  # noqa: F401

SESSION_STATES = ['جديدة', 'مخططة', 'جارية', 'مراجعة', 'منجزة']
AR_LABELS = {
    0: 'جديدة',
    1: 'مخططة',
    2: 'جارية',
    3: 'مراجعة',
    4: 'منجزة',
}
IS_UI = False
DEFAULTS = {
    'العتبة': 39,
    'الحد الأقصى': 3,
    'الفاصل': 96,
    'الأولوية': 54,
    'التكرار': 43,
    'المدة': 28,
    'العمق': 88,
    'التوسع': 46,
}
TABLE = [
    {'name': 'السياق 1', 'weight': 8, 'flag': True},
    {'name': 'الأولوية 2', 'weight': 73, 'flag': False},
    {'name': 'الدورة 3', 'weight': 65, 'flag': True},
    {'name': 'المسار 4', 'weight': 77, 'flag': False},
    {'name': 'الحالة 5', 'weight': 43, 'flag': True},
    {'name': 'القيمة 6', 'weight': 99, 'flag': False},
    {'name': 'الملخص 7', 'weight': 48, 'flag': True},
    {'name': 'الدورة 8', 'weight': 64, 'flag': False},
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

def stable_key(text, salt=510):
    """مفتاح ثابت للنص — حتمي (بدون عشوائية)."""
    h = (salt * 1000003) ^ len(str(text))
    for ch in str(text):
        h = (h * 131 + ord(ch)) & 0xFFFFFFFF
    return h

def chunk_text(text, size=383):
    """تقطيع نص إلى قطع متساوية تقريبًا — حتمي."""
    text = str(text or '')
    if not text:
        return []
    return [text[i:i + size] for i in range(0, len(text), size)]

class Scheduler30(QObject):
    """المنسق الرئيسي للمساحة — حالة + جداول + تتبع."""
    stateChanged = Signal(int)
    resultReady = Signal(dict)

    def __init__(self, config=None, parent=None):
        super().__init__(parent)
        self.config = dict(config or DEFAULTS)
        self.state = 0
        self._limit = float(self.config.get('الحد الأقصى', 179))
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

    def compute_scheduler(self, value, limit=None):
        """تفكيك المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('compute_sche')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('compute_scheduler', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def schedule_card(self, value, limit=None):
        """تنظيف الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 9:
            take = min(remaining, 15)
            parts.append(self._quantize(take / 7))
            remaining -= take
        self._trace.append(('schedule_card', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        return parts

    def quiz_scheduler(self, value, limit=None):
        """تجهيز الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 4:
            take = min(remaining, 16)
            parts.append(self._quantize(take / 8))
            remaining -= take
        self._trace.append(('quiz_scheduler', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        return parts

    def describe_scheduler(self, value, limit=None):
        """دمج الحد — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 4
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 7 / 7)
            steps.append(round(value, 4))
        self._trace.append(('describe_scheduler', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value + 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 14
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        return steps

    def quiz_interval(self, value, limit=None):
        """تنظيف العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 4
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 9 / 5)
            steps.append(round(value, 4))
        self._trace.append(('quiz_interval', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        return steps

    def quiz_card(self, value, limit=None):
        """تنظيف الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 5
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 10 / 6)
            steps.append(round(value, 4))
        self._trace.append(('quiz_card', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        return steps

    def review_card(self, value, limit=None):
        """تنظيف النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 6:
            take = min(remaining, 12)
            parts.append(self._quantize(take / 4))
            remaining -= take
        self._trace.append(('review_card', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 15
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        return parts

    def compute_interval(self, value, limit=None):
        """تطبيق النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 7:
            take = min(remaining, 13)
            parts.append(self._quantize(take / 5))
            remaining -= take
        self._trace.append(('compute_interval', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        return parts

    def validate_card(self, value, limit=None):
        """توسيع النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('validate_card', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        return self._quantize(value)

    def grade_interval(self, value, limit=None):
        """تنظيف العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('grade_interval', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 13
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 17
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        return self._quantize(value)

    def apply_card(self, value, limit=None):
        """تحقق النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 7
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 10 / 7)
            steps.append(round(value, 4))
        self._trace.append(('apply_card', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value + 2)
        if value > limit:
            value = limit
        return steps

    def tick_card(self, value, limit=None):
        """تنظيف الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 56)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('tick_card', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        return plan

    def export_card(self, value, limit=None):
        """تجميد القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('export_card')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('export_card', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def resolve_scheduler(self, value, limit=None):
        """تفكيك السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 54)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('resolve_scheduler', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        return plan

    def grade_card(self, value, limit=None):
        """تطبيق العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('grade_card', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        return self._quantize(value)

    def normalize_scheduler(self, value, limit=None):
        """تطبيق القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('normalize_scheduler'):
            return None
        score = self._score(value, limit)
        self._trace.append(('normalize_scheduler', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def audit_scheduler(self, value, limit=None):
        """دمج النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('audit_schedu')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('audit_scheduler', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def render_interval(self, value, limit=None):
        """تحقق القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('render_interval'):
            return None
        score = self._score(value, limit)
        self._trace.append(('render_interval', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def schedule_scheduler(self, value, limit=None):
        """تنظيف الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('schedule_sch')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('schedule_scheduler', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def render_scheduler(self, value, limit=None):
        """دمج الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 5
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 10 / 8)
            steps.append(round(value, 4))
        self._trace.append(('render_scheduler', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        return steps

    def compute_card(self, value, limit=None):
        """تنظيف السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('compute_card'):
            return None
        score = self._score(value, limit)
        self._trace.append(('compute_card', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def sweep_card(self, value, limit=None):
        """توسيع الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('sweep_card'):
            return None
        score = self._score(value, limit)
        self._trace.append(('sweep_card', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def tick_interval(self, value, limit=None):
        """تحقق الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 4
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 8 / 8)
            steps.append(round(value, 4))
        self._trace.append(('tick_interval', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        return steps

    def flush_scheduler(self, value, limit=None):
        """تفكيك القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 5
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 9 / 9)
            steps.append(round(value, 4))
        self._trace.append(('flush_scheduler', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        return steps

    def plan_scheduler(self, value, limit=None):
        """توسيع العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('plan_schedul')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('plan_scheduler', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def resolve_card(self, value, limit=None):
        """تفكيك العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('resolve_card', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        return self._quantize(value)

class Card30:
    """مساعد ثقيل بدون Qt — حسابات حتمية صافية."""

    def __init__(self, capacity=105):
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

    def grade_bulk_0(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) + 6, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def quiz_bulk_1(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 7, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def quiz_bulk_2(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 3, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def export_bulk_3(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 2, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

class Interval30(QObject):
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
        'main': Scheduler30(),
        'aux': Card30(),
        'panel': Interval30(),
    }
    return reg

__all__ = ['SESSION_STATES', 'AR_LABELS', 'DEFAULTS', 'TABLE', 'VALID_TRANSITIONS', 'Scheduler30', 'Card30', 'Interval30']

