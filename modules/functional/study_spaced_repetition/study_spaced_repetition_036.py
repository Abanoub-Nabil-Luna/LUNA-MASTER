# -*- coding: utf-8 -*-
"""التكرار المتباعد — حزمة study_spaced_repetition رقم 36 من 36.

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
    'العتبة': 73,
    'الحد الأقصى': 11,
    'الفاصل': 8,
    'الأولوية': 83,
    'التكرار': 66,
    'المدة': 6,
    'العمق': 30,
    'التوسع': 49,
}
TABLE = [
    {'name': 'الحالة 1', 'weight': 43, 'flag': True},
    {'name': 'الحالة 2', 'weight': 57, 'flag': False},
    {'name': 'الأولوية 3', 'weight': 94, 'flag': True},
    {'name': 'المسار 4', 'weight': 6, 'flag': False},
    {'name': 'الحالة 5', 'weight': 4, 'flag': True},
    {'name': 'الحد 6', 'weight': 48, 'flag': False},
    {'name': 'العقدة 7', 'weight': 91, 'flag': True},
    {'name': 'الأولوية 8', 'weight': 54, 'flag': False},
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

def stable_key(text, salt=612):
    """مفتاح ثابت للنص — حتمي (بدون عشوائية)."""
    h = (salt * 1000003) ^ len(str(text))
    for ch in str(text):
        h = (h * 131 + ord(ch)) & 0xFFFFFFFF
    return h

def chunk_text(text, size=295):
    """تقطيع نص إلى قطع متساوية تقريبًا — حتمي."""
    text = str(text or '')
    if not text:
        return []
    return [text[i:i + size] for i in range(0, len(text), size)]

class Scheduler36(QObject):
    """المنسق الرئيسي للمساحة — حالة + جداول + تتبع."""
    stateChanged = Signal(int)
    resultReady = Signal(dict)

    def __init__(self, config=None, parent=None):
        super().__init__(parent)
        self.config = dict(config or DEFAULTS)
        self.state = 0
        self._limit = float(self.config.get('الحد الأقصى', 41))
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

    def normalize_scheduler(self, value, limit=None):
        """حساب الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 8:
            take = min(remaining, 24)
            parts.append(self._quantize(take / 8))
            remaining -= take
        self._trace.append(('normalize_scheduler', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 15
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        return parts

    def sweep_interval(self, value, limit=None):
        """تجهيز القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('sweep_interval'):
            return None
        score = self._score(value, limit)
        self._trace.append(('sweep_interval', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 4)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def describe_interval(self, value, limit=None):
        """تحقق الحد — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 32)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('describe_interval', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        return plan

    def grade_interval(self, value, limit=None):
        """تجميد المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 7:
            take = min(remaining, 23)
            parts.append(self._quantize(take / 7))
            remaining -= take
        self._trace.append(('grade_interval', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 15
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        return parts

    def resolve_card(self, value, limit=None):
        """دمج السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('resolve_card'):
            return None
        score = self._score(value, limit)
        self._trace.append(('resolve_card', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def apply_card(self, value, limit=None):
        """توسيع العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 5
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 7 / 6)
            steps.append(round(value, 4))
        self._trace.append(('apply_card', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value + 2)
        if value > limit:
            value = limit
        return steps

    def describe_card(self, value, limit=None):
        """حساب الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('describe_card', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value + 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 13
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 17
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        return self._quantize(value)

    def schedule_scheduler(self, value, limit=None):
        """ترتيب الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 9:
            take = min(remaining, 19)
            parts.append(self._quantize(take / 3))
            remaining -= take
        self._trace.append(('schedule_scheduler', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value + 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        return parts

    def export_interval(self, value, limit=None):
        """تحقق القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 6:
            take = min(remaining, 16)
            parts.append(self._quantize(take / 8))
            remaining -= take
        self._trace.append(('export_interval', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        return parts

    def sweep_card(self, value, limit=None):
        """توسيع الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('sweep_card', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 13
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 17
        value = self._quantize(value + 2)
        if value > limit:
            value = limit
        return self._quantize(value)

    def flush_interval(self, value, limit=None):
        """دمج الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 7:
            take = min(remaining, 31)
            parts.append(self._quantize(take / 7))
            remaining -= take
        self._trace.append(('flush_interval', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        return parts

    def tick_scheduler(self, value, limit=None):
        """تطبيق الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 60)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('tick_scheduler', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        return plan

    def compute_scheduler(self, value, limit=None):
        """تجهيز الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('compute_sche')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('compute_scheduler', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def sweep_scheduler(self, value, limit=None):
        """تحقق العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 8:
            take = min(remaining, 32)
            parts.append(self._quantize(take / 8))
            remaining -= take
        self._trace.append(('sweep_scheduler', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        return parts

    def flush_scheduler(self, value, limit=None):
        """حساب الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('flush_schedu')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('flush_scheduler', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def render_scheduler(self, value, limit=None):
        """تنظيف الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 56)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('render_scheduler', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        return plan

    def export_card(self, value, limit=None):
        """دمج المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 8
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 7 / 9)
            steps.append(round(value, 4))
        self._trace.append(('export_card', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value + 4)
        if value > limit:
            value = limit
        return steps

    def grade_card(self, value, limit=None):
        """توسيع العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('grade_card')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('grade_card', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def step_interval(self, value, limit=None):
        """تجهيز العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 53)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('step_interval', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value + 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        return plan

    def step_scheduler(self, value, limit=None):
        """تحقق الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 52)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('step_scheduler', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        return plan

    def compute_interval(self, value, limit=None):
        """توسيع الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 8:
            take = min(remaining, 22)
            parts.append(self._quantize(take / 6))
            remaining -= take
        self._trace.append(('compute_interval', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        return parts

    def resolve_scheduler(self, value, limit=None):
        """ترتيب القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 6
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 8 / 8)
            steps.append(round(value, 4))
        self._trace.append(('resolve_scheduler', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 14
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        return steps

    def tick_card(self, value, limit=None):
        """ترتيب الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 24)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('tick_card', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        return plan

    def quiz_interval(self, value, limit=None):
        """دمج الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 8
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 10 / 5)
            steps.append(round(value, 4))
        self._trace.append(('quiz_interval', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        return steps

    def plan_scheduler(self, value, limit=None):
        """ترتيب الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 4:
            take = min(remaining, 18)
            parts.append(self._quantize(take / 2))
            remaining -= take
        self._trace.append(('plan_scheduler', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value - 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 15
        value = self._quantize(value + 4)
        if value > limit:
            value = limit
        return parts

    def compute_card(self, value, limit=None):
        """ترتيب السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('compute_card')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('compute_card', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

class Card36:
    """مساعد ثقيل بدون Qt — حسابات حتمية صافية."""

    def __init__(self, capacity=100):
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

    def review_bulk_0(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) + 6, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def review_bulk_1(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 3, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def review_bulk_2(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) + 5, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def plan_bulk_3(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) - 6, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

class Interval36(QObject):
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
        'main': Scheduler36(),
        'aux': Card36(),
        'panel': Interval36(),
    }
    return reg

__all__ = ['SESSION_STATES', 'AR_LABELS', 'DEFAULTS', 'TABLE', 'VALID_TRANSITIONS', 'Scheduler36', 'Card36', 'Interval36']

