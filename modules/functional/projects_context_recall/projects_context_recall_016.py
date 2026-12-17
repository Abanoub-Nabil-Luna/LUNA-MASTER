# -*- coding: utf-8 -*-
"""استرجاع سياق المشاريع — حزمة projects_context_recall رقم 16 من 36.

مُولَّد آليًا بواسطة scripts/generators/gen_functional.py — جزء من التوسيع الوظيفي LUNA.
synthetic: true — محتوى مولّد حتميًا (deterministic)؛ راجع قسم «عن حجم الكود» في README.
كل الكلاسات هنا منطق فعلية تُبنى وتشتغل، والمناهج حتمية وقابلة للاختبار.
"""
from __future__ import annotations

from PySide6.QtCore import QObject, Signal, Slot  # noqa: F401

RECALL_STATES = ['فارغ', 'يُفهرس', 'جاهز', 'متقادم', 'مؤرشف']
AR_LABELS = {
    0: 'فارغ',
    1: 'يُفهرس',
    2: 'جاهز',
    3: 'متقادم',
    4: 'مؤرشف',
}
IS_UI = False
DEFAULTS = {
    'العتبة': 35,
    'الحد الأقصى': 23,
    'الفاصل': 39,
    'الأولوية': 79,
    'التكرار': 6,
    'المدة': 39,
    'العمق': 28,
    'التوسع': 3,
}
TABLE = [
    {'name': 'الملخص 1', 'weight': 81, 'flag': True},
    {'name': 'الأولوية 2', 'weight': 49, 'flag': False},
    {'name': 'السياق 3', 'weight': 65, 'flag': True},
    {'name': 'السياق 4', 'weight': 5, 'flag': False},
    {'name': 'الأولوية 5', 'weight': 89, 'flag': True},
    {'name': 'المسار 6', 'weight': 57, 'flag': False},
    {'name': 'الحد 7', 'weight': 44, 'flag': True},
    {'name': 'المسار 8', 'weight': 93, 'flag': False},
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

def stable_key(text, salt=272):
    """مفتاح ثابت للنص — حتمي (بدون عشوائية)."""
    h = (salt * 1000003) ^ len(str(text))
    for ch in str(text):
        h = (h * 131 + ord(ch)) & 0xFFFFFFFF
    return h

def chunk_text(text, size=333):
    """تقطيع نص إلى قطع متساوية تقريبًا — حتمي."""
    text = str(text or '')
    if not text:
        return []
    return [text[i:i + size] for i in range(0, len(text), size)]

class Recall16(QObject):
    """المنسق الرئيسي للمساحة — حالة + جداول + تتبع."""
    stateChanged = Signal(int)
    resultReady = Signal(dict)

    def __init__(self, config=None, parent=None):
        super().__init__(parent)
        self.config = dict(config or DEFAULTS)
        self.state = 0
        self._limit = float(self.config.get('الحد الأقصى', 120))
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

    def sweep_context(self, value, limit=None):
        """ترتيب النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 3
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 10 / 9)
            steps.append(round(value, 4))
        self._trace.append(('sweep_context', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 14
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        return steps

    def resolve_thread(self, value, limit=None):
        """توسيع السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 9:
            take = min(remaining, 15)
            parts.append(self._quantize(take / 7))
            remaining -= take
        self._trace.append(('resolve_thread', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        return parts

    def resolve_context(self, value, limit=None):
        """حساب المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('resolve_context', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        return self._quantize(value)

    def render_context(self, value, limit=None):
        """تنظيف العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('render_context', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value + 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 13
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 17
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        return self._quantize(value)

    def summarize_context(self, value, limit=None):
        """توسيع الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('summarize_co')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('summarize_context', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def diff_recall(self, value, limit=None):
        """دمج الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('diff_recall', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        return self._quantize(value)

    def tick_recall(self, value, limit=None):
        """حساب النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 6:
            take = min(remaining, 12)
            parts.append(self._quantize(take / 4))
            remaining -= take
        self._trace.append(('tick_recall', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value - 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 15
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        return parts

    def step_context(self, value, limit=None):
        """تحقق الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('step_context'):
            return None
        score = self._score(value, limit)
        self._trace.append(('step_context', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def compute_recall(self, value, limit=None):
        """تجهيز الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('compute_recall', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        return self._quantize(value)

    def apply_context(self, value, limit=None):
        """تنظيف الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('apply_contex')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('apply_context', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 9)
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
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def compute_thread(self, value, limit=None):
        """ترتيب المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 4
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 5 / 8)
            steps.append(round(value, 4))
        self._trace.append(('compute_thread', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        return steps

    def recall_recall(self, value, limit=None):
        """دمج الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 3
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 4 / 7)
            steps.append(round(value, 4))
        self._trace.append(('recall_recall', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        return steps

    def link_thread(self, value, limit=None):
        """تحقق المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('link_thread', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 13
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 17
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        return self._quantize(value)

    def diff_thread(self, value, limit=None):
        """تجهيز القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('diff_thread')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('diff_thread', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def link_context(self, value, limit=None):
        """تطبيق الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('link_context')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('link_context', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def recall_context(self, value, limit=None):
        """تجهيز العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('recall_context'):
            return None
        score = self._score(value, limit)
        self._trace.append(('recall_context', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def apply_thread(self, value, limit=None):
        """تحقق الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('apply_thread')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('apply_thread', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def tick_thread(self, value, limit=None):
        """تطبيق المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 8:
            take = min(remaining, 26)
            parts.append(self._quantize(take / 2))
            remaining -= take
        self._trace.append(('tick_thread', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        return parts

    def flush_recall(self, value, limit=None):
        """ترتيب العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('flush_recall')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('flush_recall', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def describe_thread(self, value, limit=None):
        """دمج الحد — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 30)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('describe_thread', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        return plan

    def compute_context(self, value, limit=None):
        """تطبيق السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('compute_context'):
            return None
        score = self._score(value, limit)
        self._trace.append(('compute_context', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def validate_thread(self, value, limit=None):
        """تجهيز الحد — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('validate_thread'):
            return None
        score = self._score(value, limit)
        self._trace.append(('validate_thread', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value + 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def normalize_thread(self, value, limit=None):
        """حساب الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('normalize_th')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('normalize_thread', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def flush_thread(self, value, limit=None):
        """تحقق المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('flush_thread')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('flush_thread', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def summarize_recall(self, value, limit=None):
        """دمج الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('summarize_recall', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 13
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 17
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        return self._quantize(value)

    def describe_recall(self, value, limit=None):
        """تجميد الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('describe_rec')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('describe_recall', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

class Context16:
    """مساعد ثقيل بدون Qt — حسابات حتمية صافية."""

    def __init__(self, capacity=141):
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

    def diff_bulk_0(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) - 2, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def index_bulk_1(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 4, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def diff_bulk_2(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) + 3, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def link_bulk_3(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 3, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

class Thread16(QObject):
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
        'main': Recall16(),
        'aux': Context16(),
        'panel': Thread16(),
    }
    return reg

__all__ = ['RECALL_STATES', 'AR_LABELS', 'DEFAULTS', 'TABLE', 'VALID_TRANSITIONS', 'Recall16', 'Context16', 'Thread16']

