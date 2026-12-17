# -*- coding: utf-8 -*-
"""دورة حياة مهام الوكلاء — حزمة agents_task_lifecycle رقم 05 من 36.

مُولَّد آليًا بواسطة scripts/generators/gen_functional.py — جزء من التوسيع الوظيفي LUNA.
synthetic: true — محتوى مولّد حتميًا (deterministic)؛ راجع قسم «عن حجم الكود» في README.
كل الكلاسات هنا منطق فعلية تُبنى وتشتغل، والمناهج حتمية وقابلة للاختبار.
"""
from __future__ import annotations

from PySide6.QtCore import QObject, Signal, Slot  # noqa: F401

TASK_STATES = ['مسودة', 'قائمة', 'تعمل', 'متوقفة مؤقتًا', 'مكتملة', 'ملغاة']
AR_LABELS = {
    0: 'مسودة',
    1: 'قائمة',
    2: 'تعمل',
    3: 'متوقفة مؤقتًا',
    4: 'مكتملة',
    5: 'ملغاة',
}
IS_UI = False
DEFAULTS = {
    'العتبة': 10,
    'الحد الأقصى': 62,
    'الفاصل': 21,
    'الأولوية': 47,
    'التكرار': 6,
    'المدة': 68,
    'العمق': 68,
    'التوسع': 97,
}
TABLE = [
    {'name': 'الدورة 1', 'weight': 10, 'flag': True},
    {'name': 'الحد 2', 'weight': 4, 'flag': False},
    {'name': 'الدورة 3', 'weight': 74, 'flag': True},
    {'name': 'الحالة 4', 'weight': 45, 'flag': False},
    {'name': 'الحد 5', 'weight': 95, 'flag': True},
    {'name': 'الحد 6', 'weight': 63, 'flag': False},
    {'name': 'السياق 7', 'weight': 80, 'flag': True},
    {'name': 'السياق 8', 'weight': 1, 'flag': False},
]
VALID_TRANSITIONS = {
    0: [1, 2, 0],
    1: [2, 3, 1],
    2: [3, 4, 2],
    3: [4, 5, 3],
    4: [5, 0, 4],
    5: [0, 1, 5],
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

def stable_key(text, salt=85):
    """مفتاح ثابت للنص — حتمي (بدون عشوائية)."""
    h = (salt * 1000003) ^ len(str(text))
    for ch in str(text):
        h = (h * 131 + ord(ch)) & 0xFFFFFFFF
    return h

def chunk_text(text, size=188):
    """تقطيع نص إلى قطع متساوية تقريبًا — حتمي."""
    text = str(text or '')
    if not text:
        return []
    return [text[i:i + size] for i in range(0, len(text), size)]

class Task05(QObject):
    """المنسق الرئيسي للمساحة — حالة + جداول + تتبع."""
    stateChanged = Signal(int)
    resultReady = Signal(dict)

    def __init__(self, config=None, parent=None):
        super().__init__(parent)
        self.config = dict(config or DEFAULTS)
        self.state = 0
        self._limit = float(self.config.get('الحد الأقصى', 169))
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

    def apply_lifecycle(self, value, limit=None):
        """تفكيك السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('apply_lifecycle', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value - 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 13
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 17
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        return self._quantize(value)

    def render_lifecycle(self, value, limit=None):
        """تطبيق السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 8:
            take = min(remaining, 48)
            parts.append(self._quantize(take / 8))
            remaining -= take
        self._trace.append(('render_lifecycle', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        return parts

    def validate_task(self, value, limit=None):
        """حساب الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('validate_tas')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('validate_task', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def resume_task(self, value, limit=None):
        """تنظيف القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('resume_task', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 13
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 17
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        return self._quantize(value)

    def apply_task(self, value, limit=None):
        """توسيع الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('apply_task', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        return self._quantize(value)

    def render_stage(self, value, limit=None):
        """تجميد الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('render_stage'):
            return None
        score = self._score(value, limit)
        self._trace.append(('render_stage', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def resolve_stage(self, value, limit=None):
        """توسيع النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 53)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('resolve_stage', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        return plan

    def step_task(self, value, limit=None):
        """تجميد الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('step_task', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        return self._quantize(value)

    def render_task(self, value, limit=None):
        """حساب الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 4
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 6 / 6)
            steps.append(round(value, 4))
        self._trace.append(('render_task', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        return steps

    def flush_lifecycle(self, value, limit=None):
        """تجهيز الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('flush_lifecycle'):
            return None
        score = self._score(value, limit)
        self._trace.append(('flush_lifecycle', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def resolve_lifecycle(self, value, limit=None):
        """تحقق القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 34)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('resolve_lifecycle', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 4)
        if value > limit:
            value = limit
        return plan

    def validate_lifecycle(self, value, limit=None):
        """ترتيب الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 5
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 3 / 5)
            steps.append(round(value, 4))
        self._trace.append(('validate_lifecycle', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        return steps

    def compute_stage(self, value, limit=None):
        """تنظيف العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('compute_stag')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('compute_stage', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value - 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def tick_task(self, value, limit=None):
        """تجميد الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('tick_task')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('tick_task', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def checkpoint_task(self, value, limit=None):
        """تفكيك القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('checkpoint_t')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('checkpoint_task', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def tick_stage(self, value, limit=None):
        """تجميد النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 2
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 7 / 9)
            steps.append(round(value, 4))
        self._trace.append(('tick_stage', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 14
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        return steps

    def tick_lifecycle(self, value, limit=None):
        """تجهيز المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 36)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('tick_lifecycle', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        return plan

    def cancel_lifecycle(self, value, limit=None):
        """حساب الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 9:
            take = min(remaining, 47)
            parts.append(self._quantize(take / 7))
            remaining -= take
        self._trace.append(('cancel_lifecycle', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        return parts

    def retry_task(self, value, limit=None):
        """دمج الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 3
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 3 / 6)
            steps.append(round(value, 4))
        self._trace.append(('retry_task', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value - 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 14
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        return steps

    def flush_stage(self, value, limit=None):
        """تحقق الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('flush_stage')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('flush_stage', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def compute_lifecycle(self, value, limit=None):
        """دمج السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('compute_life')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('compute_lifecycle', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def audit_task(self, value, limit=None):
        """تجهيز الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('audit_task')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('audit_task', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def sweep_lifecycle(self, value, limit=None):
        """تجهيز الحد — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 67)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('sweep_lifecycle', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        return plan

    def step_stage(self, value, limit=None):
        """حساب الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('step_stage')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('step_stage', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def audit_lifecycle(self, value, limit=None):
        """دمج الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 65)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('audit_lifecycle', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        return plan

    def step_lifecycle(self, value, limit=None):
        """تنظيف النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 64)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('step_lifecycle', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 2)
        if value > limit:
            value = limit
        return plan

class Lifecycle05:
    """مساعد ثقيل بدون Qt — حسابات حتمية صافية."""

    def __init__(self, capacity=134):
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

    def resume_bulk_0(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) + 2, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def finish_bulk_1(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) - 5, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def spawn_bulk_2(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) + 7, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def cancel_bulk_3(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 5, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

class Stage05(QObject):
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
        'main': Task05(),
        'aux': Lifecycle05(),
        'panel': Stage05(),
    }
    return reg

__all__ = ['TASK_STATES', 'AR_LABELS', 'DEFAULTS', 'TABLE', 'VALID_TRANSITIONS', 'Task05', 'Lifecycle05', 'Stage05']

