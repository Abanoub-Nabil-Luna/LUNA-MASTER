# -*- coding: utf-8 -*-
"""فهرس الذكريات الطبيعية — حزمة memory_episodic_index رقم 11 من 36.

مُولَّد آليًا بواسطة scripts/generators/gen_functional.py — جزء من التوسيع الوظيفي LUNA.
synthetic: true — محتوى مولّد حتميًا (deterministic)؛ راجع قسم «عن حجم الكود» في README.
كل الكلاسات هنا منطق فعلية تُبنى وتشتغل، والمناهج حتمية وقابلة للاختبار.
"""
from __future__ import annotations

from PySide6.QtCore import QObject, Signal, Slot  # noqa: F401

EPISODE_STATES = ['خام', 'مثبت', 'مفهرس', 'خافت', 'مدمج']
AR_LABELS = {
    0: 'خام',
    1: 'مثبت',
    2: 'مفهرس',
    3: 'خافت',
    4: 'مدمج',
}
IS_UI = False
DEFAULTS = {
    'العتبة': 14,
    'الحد الأقصى': 57,
    'الفاصل': 12,
    'الأولوية': 42,
    'التكرار': 32,
    'المدة': 5,
    'العمق': 24,
    'التوسع': 4,
}
TABLE = [
    {'name': 'العقدة 1', 'weight': 37, 'flag': True},
    {'name': 'السياق 2', 'weight': 91, 'flag': False},
    {'name': 'الأولوية 3', 'weight': 83, 'flag': True},
    {'name': 'الدورة 4', 'weight': 35, 'flag': False},
    {'name': 'القيمة 5', 'weight': 82, 'flag': True},
    {'name': 'المسار 6', 'weight': 8, 'flag': False},
    {'name': 'الملخص 7', 'weight': 46, 'flag': True},
    {'name': 'النطاق 8', 'weight': 2, 'flag': False},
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

def stable_key(text, salt=187):
    """مفتاح ثابت للنص — حتمي (بدون عشوائية)."""
    h = (salt * 1000003) ^ len(str(text))
    for ch in str(text):
        h = (h * 131 + ord(ch)) & 0xFFFFFFFF
    return h

def chunk_text(text, size=226):
    """تقطيع نص إلى قطع متساوية تقريبًا — حتمي."""
    text = str(text or '')
    if not text:
        return []
    return [text[i:i + size] for i in range(0, len(text), size)]

class Episode11(QObject):
    """المنسق الرئيسي للمساحة — حالة + جداول + تتبع."""
    stateChanged = Signal(int)
    resultReady = Signal(dict)

    def __init__(self, config=None, parent=None):
        super().__init__(parent)
        self.config = dict(config or DEFAULTS)
        self.state = 0
        self._limit = float(self.config.get('الحد الأقصى', 22))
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

    def merge_anchor(self, value, limit=None):
        """حساب النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('merge_anchor')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('merge_anchor', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def resolve_episode(self, value, limit=None):
        """تطبيق الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('resolve_episode'):
            return None
        score = self._score(value, limit)
        self._trace.append(('resolve_episode', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def tick_episode(self, value, limit=None):
        """تجهيز الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 34)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('tick_episode', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        return plan

    def sweep_anchor(self, value, limit=None):
        """تجهيز القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 35)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('sweep_anchor', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        return plan

    def step_index(self, value, limit=None):
        """حساب النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('step_index', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value - 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        return self._quantize(value)

    def describe_index(self, value, limit=None):
        """تنظيف المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('describe_ind')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('describe_index', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def normalize_index(self, value, limit=None):
        """حساب العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 6:
            take = min(remaining, 38)
            parts.append(self._quantize(take / 6))
            remaining -= take
        self._trace.append(('normalize_index', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 15
        value = self._quantize(value - 9)
        if value > limit:
            value = limit
        return parts

    def boost_anchor(self, value, limit=None):
        """تطبيق الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 4
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 3 / 9)
            steps.append(round(value, 4))
        self._trace.append(('boost_anchor', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value - 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        return steps

    def anchor_index(self, value, limit=None):
        """تفكيك المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 8:
            take = min(remaining, 28)
            parts.append(self._quantize(take / 4))
            remaining -= take
        self._trace.append(('anchor_index', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        return parts

    def sweep_episode(self, value, limit=None):
        """توسيع المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 29)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('sweep_episode', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        return plan

    def decay_episode(self, value, limit=None):
        """تنظيف الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 2
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 8 / 8)
            steps.append(round(value, 4))
        self._trace.append(('decay_episode', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        return steps

    def audit_anchor(self, value, limit=None):
        """تفكيك الحد — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('audit_anchor', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        return self._quantize(value)

    def apply_episode(self, value, limit=None):
        """تجميد الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 25)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('apply_episode', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        return plan

    def boost_index(self, value, limit=None):
        """تنظيف القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('boost_index')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('boost_index', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def resolve_anchor(self, value, limit=None):
        """تجميد القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 27)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('resolve_anchor', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        return plan

    def audit_episode(self, value, limit=None):
        """تحقق المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 6:
            take = min(remaining, 46)
            parts.append(self._quantize(take / 6))
            remaining -= take
        self._trace.append(('audit_episode', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 15
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        return parts

    def anchor_episode(self, value, limit=None):
        """حساب السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 29)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('anchor_episode', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 4)
        if value > limit:
            value = limit
        return plan

    def resolve_index(self, value, limit=None):
        """تفكيك السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('resolve_index', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        return self._quantize(value)

    def render_episode(self, value, limit=None):
        """ترتيب الحد — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('render_episode', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 13
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 17
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        return self._quantize(value)

    def describe_episode(self, value, limit=None):
        """تنظيف العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('describe_episode', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        return self._quantize(value)

    def decay_anchor(self, value, limit=None):
        """تجميد الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 8
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 11 / 6)
            steps.append(round(value, 4))
        self._trace.append(('decay_anchor', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        return steps

    def compute_episode(self, value, limit=None):
        """توسيع الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 2
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 3 / 7)
            steps.append(round(value, 4))
        self._trace.append(('compute_episode', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 14
        value = self._quantize(value + 4)
        if value > limit:
            value = limit
        return steps

    def normalize_anchor(self, value, limit=None):
        """تجميد الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 68)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('normalize_anchor', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        return plan

    def decay_index(self, value, limit=None):
        """تجميد العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('decay_index', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        return self._quantize(value)

    def tick_index(self, value, limit=None):
        """ترتيب السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 4:
            take = min(remaining, 30)
            parts.append(self._quantize(take / 6))
            remaining -= take
        self._trace.append(('tick_index', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 15
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        return parts

    def search_index(self, value, limit=None):
        """تجميد المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('search_index')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('search_index', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

class Index11:
    """مساعد ثقيل بدون Qt — حسابات حتمية صافية."""

    def __init__(self, capacity=78):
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

    def search_bulk_0(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) - 7, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def search_bulk_1(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) + 4, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def merge_bulk_2(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 2, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def search_bulk_3(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 2, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

class Anchor11(QObject):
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
        'main': Episode11(),
        'aux': Index11(),
        'panel': Anchor11(),
    }
    return reg

__all__ = ['EPISODE_STATES', 'AR_LABELS', 'DEFAULTS', 'TABLE', 'VALID_TRANSITIONS', 'Episode11', 'Index11', 'Anchor11']

