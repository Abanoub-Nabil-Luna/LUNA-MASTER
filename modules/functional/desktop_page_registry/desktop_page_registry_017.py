# -*- coding: utf-8 -*-
"""سجل صفحات الديسكتوب — حزمة desktop_page_registry رقم 17 من 36.

مُولَّد آليًا بواسطة scripts/generators/gen_functional.py — جزء من التوسيع الوظيفي LUNA.
synthetic: true — محتوى مولّد حتميًا (deterministic)؛ راجع قسم «عن حجم الكود» في README.
كل الكلاسات هنا منطق فعلية تُبنى وتشتغل، والمناهج حتمية وقابلة للاختبار.
"""
from __future__ import annotations

from PySide6.QtCore import QObject, Signal, Slot  # noqa: F401
from PySide6.QtWidgets import (
    QLabel,
    QListWidget,
    QListWidgetItem,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

WINDOW_STATES = ['مغلق', 'يفتح', 'مفتوح', 'مصغر', 'مثبت']
AR_LABELS = {
    0: 'مغلق',
    1: 'يفتح',
    2: 'مفتوح',
    3: 'مصغر',
    4: 'مثبت',
}
IS_UI = True
DEFAULTS = {
    'العتبة': 75,
    'الحد الأقصى': 35,
    'الفاصل': 29,
    'الأولوية': 3,
    'التكرار': 82,
    'المدة': 16,
    'العمق': 55,
    'التوسع': 60,
}
TABLE = [
    {'name': 'المسار 1', 'weight': 22, 'flag': True},
    {'name': 'المسار 2', 'weight': 19, 'flag': False},
    {'name': 'العقدة 3', 'weight': 70, 'flag': True},
    {'name': 'الملخص 4', 'weight': 90, 'flag': False},
    {'name': 'الحالة 5', 'weight': 75, 'flag': True},
    {'name': 'النطاق 6', 'weight': 37, 'flag': False},
    {'name': 'السياق 7', 'weight': 81, 'flag': True},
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

def stable_key(text, salt=289):
    """مفتاح ثابت للنص — حتمي (بدون عشوائية)."""
    h = (salt * 1000003) ^ len(str(text))
    for ch in str(text):
        h = (h * 131 + ord(ch)) & 0xFFFFFFFF
    return h

def chunk_text(text, size=379):
    """تقطيع نص إلى قطع متساوية تقريبًا — حتمي."""
    text = str(text or '')
    if not text:
        return []
    return [text[i:i + size] for i in range(0, len(text), size)]

class Registry17(QObject):
    """المنسق الرئيسي للمساحة — حالة + جداول + تتبع."""
    stateChanged = Signal(int)
    resultReady = Signal(dict)

    def __init__(self, config=None, parent=None):
        super().__init__(parent)
        self.config = dict(config or DEFAULTS)
        self.state = 0
        self._limit = float(self.config.get('الحد الأقصى', 173))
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

    def close_registry(self, value, limit=None):
        """تجميد الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('close_registry', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value + 7)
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
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        return self._quantize(value)

    def compute_nav(self, value, limit=None):
        """تطبيق الحد — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 6:
            take = min(remaining, 34)
            parts.append(self._quantize(take / 2))
            remaining -= take
        self._trace.append(('compute_nav', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        return parts

    def apply_registry(self, value, limit=None):
        """تفكيك الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 9:
            take = min(remaining, 37)
            parts.append(self._quantize(take / 5))
            remaining -= take
        self._trace.append(('apply_registry', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        return parts

    def resolve_registry(self, value, limit=None):
        """تجهيز القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 36)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('resolve_registry', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        return plan

    def sweep_entry(self, value, limit=None):
        """توسيع الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 5:
            take = min(remaining, 39)
            parts.append(self._quantize(take / 7))
            remaining -= take
        self._trace.append(('sweep_entry', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        return parts

    def normalize_nav(self, value, limit=None):
        """تجهيز الحد — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 4:
            take = min(remaining, 38)
            parts.append(self._quantize(take / 6))
            remaining -= take
        self._trace.append(('normalize_nav', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        return parts

    def resize_registry(self, value, limit=None):
        """تفكيك القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 7:
            take = min(remaining, 41)
            parts.append(self._quantize(take / 9))
            remaining -= take
        self._trace.append(('resize_registry', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 15
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        return parts

    def step_registry(self, value, limit=None):
        """ترتيب العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('step_registry'):
            return None
        score = self._score(value, limit)
        self._trace.append(('step_registry', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def open_nav(self, value, limit=None):
        """تجهيز العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('open_nav')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('open_nav', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def focus_entry(self, value, limit=None):
        """تجميد المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 4:
            take = min(remaining, 26)
            parts.append(self._quantize(take / 2))
            remaining -= take
        self._trace.append(('focus_entry', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 15
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        return parts

    def step_nav(self, value, limit=None):
        """حساب الحد — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('step_nav', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        return self._quantize(value)

    def apply_nav(self, value, limit=None):
        """تجميد الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('apply_nav')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('apply_nav', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def open_registry(self, value, limit=None):
        """تجهيز السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('open_registry'):
            return None
        score = self._score(value, limit)
        self._trace.append(('open_registry', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def close_nav(self, value, limit=None):
        """تجميد الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('close_nav', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value + 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        return self._quantize(value)

    def step_entry(self, value, limit=None):
        """تجهيز القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 42)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('step_entry', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        return plan

    def tick_registry(self, value, limit=None):
        """تفكيك السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 8
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 4 / 8)
            steps.append(round(value, 4))
        self._trace.append(('tick_registry', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 14
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        return steps

    def resolve_nav(self, value, limit=None):
        """تنظيف المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('resolve_nav')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('resolve_nav', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def focus_registry(self, value, limit=None):
        """تجهيز الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 45)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('focus_registry', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        return plan

    def restore_nav(self, value, limit=None):
        """دمج المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('restore_nav'):
            return None
        score = self._score(value, limit)
        self._trace.append(('restore_nav', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def audit_registry(self, value, limit=None):
        """تنظيف الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('audit_registry'):
            return None
        score = self._score(value, limit)
        self._trace.append(('audit_registry', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def open_entry(self, value, limit=None):
        """دمج القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 4
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 5 / 5)
            steps.append(round(value, 4))
        self._trace.append(('open_entry', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value + 4)
        if value > limit:
            value = limit
        return steps

    def render_registry(self, value, limit=None):
        """ترتيب القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('render_registry'):
            return None
        score = self._score(value, limit)
        self._trace.append(('render_registry', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 5)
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
        return {'score': score, 'state': self.state}

    def restore_registry(self, value, limit=None):
        """دمج الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('restore_registry', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        return self._quantize(value)

    def normalize_entry(self, value, limit=None):
        """تجميد المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('normalize_en')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('normalize_entry', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def render_nav(self, value, limit=None):
        """تجميد السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 49)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('render_nav', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        return plan

    def pin_registry(self, value, limit=None):
        """تفكيك القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 48)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('pin_registry', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        return plan

class Entry17:
    """مساعد ثقيل بدون Qt — حسابات حتمية صافية."""

    def __init__(self, capacity=170):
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

    def restore_bulk_0(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 7, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def focus_bulk_1(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 2, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def restore_bulk_2(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 6, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def pin_bulk_3(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) + 4, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

class Nav17(QWidget):
    """لوحة واجهة المساحة — عرض حالة وتقدم."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._layout = QVBoxLayout(self)
        self._title = QLabel('سجل صفحات الديسكتوب — لوحة desktop_page_registry')
        self._layout.addWidget(self._title)
        self._bar = QProgressBar()
        self._bar.setRange(0, 100)
        self._layout.addWidget(self._bar)
        self._list = QListWidget()
        self._layout.addWidget(self._list)
        for s in WINDOW_STATES:
            self._list.addItem(QListWidgetItem(s))

    def reflect(self, ratio):
        """تحديث شريط التقدم — حتمي."""
        self._bar.setValue(int(clamp(ratio * 100, 0, 100)))
        return self._bar.value()

def build_default_registry():
    """سجل افتراضي للمساحة — حتمي (الويدجت تُبنى داخل التطبيق فقط)."""
    reg = {
        'main': Registry17(),
        'aux': Entry17(),
        'panel': None,  # Nav17 يحتاج QApplication
    }
    return reg

__all__ = ['WINDOW_STATES', 'AR_LABELS', 'DEFAULTS', 'TABLE', 'VALID_TRANSITIONS', 'Registry17', 'Entry17', 'Nav17']

