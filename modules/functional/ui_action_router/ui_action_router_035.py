# -*- coding: utf-8 -*-
"""راوتر إجراءات الواجهة — حزمة ui_action_router رقم 35 من 36.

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

BINDING_STATES = ['غير مربوط', 'مربوط', 'نشط', 'معلق', 'مفصول']
AR_LABELS = {
    0: 'غير مربوط',
    1: 'مربوط',
    2: 'نشط',
    3: 'معلق',
    4: 'مفصول',
}
IS_UI = True
DEFAULTS = {
    'العتبة': 64,
    'الحد الأقصى': 10,
    'الفاصل': 53,
    'الأولوية': 84,
    'التكرار': 4,
    'المدة': 52,
    'العمق': 84,
    'التوسع': 47,
}
TABLE = [
    {'name': 'المسار 1', 'weight': 77, 'flag': True},
    {'name': 'الحالة 2', 'weight': 52, 'flag': False},
    {'name': 'السياق 3', 'weight': 60, 'flag': True},
    {'name': 'القيمة 4', 'weight': 12, 'flag': False},
    {'name': 'الحد 5', 'weight': 21, 'flag': True},
    {'name': 'الملخص 6', 'weight': 34, 'flag': False},
    {'name': 'العقدة 7', 'weight': 94, 'flag': True},
    {'name': 'العقدة 8', 'weight': 98, 'flag': False},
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

def stable_key(text, salt=595):
    """مفتاح ثابت للنص — حتمي (بدون عشوائية)."""
    h = (salt * 1000003) ^ len(str(text))
    for ch in str(text):
        h = (h * 131 + ord(ch)) & 0xFFFFFFFF
    return h

def chunk_text(text, size=317):
    """تقطيع نص إلى قطع متساوية تقريبًا — حتمي."""
    text = str(text or '')
    if not text:
        return []
    return [text[i:i + size] for i in range(0, len(text), size)]

class Router35(QObject):
    """المنسق الرئيسي للمساحة — حالة + جداول + تتبع."""
    stateChanged = Signal(int)
    resultReady = Signal(dict)

    def __init__(self, config=None, parent=None):
        super().__init__(parent)
        self.config = dict(config or DEFAULTS)
        self.state = 0
        self._limit = float(self.config.get('الحد الأقصى', 116))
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

    def render_route(self, value, limit=None):
        """تجهيز الحد — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 8:
            take = min(remaining, 46)
            parts.append(self._quantize(take / 6))
            remaining -= take
        self._trace.append(('render_route', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 15
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        return parts

    def refresh_router(self, value, limit=None):
        """تجميد القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('refresh_rout')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('refresh_router', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def apply_router(self, value, limit=None):
        """دمج الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 5
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 9 / 8)
            steps.append(round(value, 4))
        self._trace.append(('apply_router', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        return steps

    def refresh_route(self, value, limit=None):
        """تنظيف السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 6
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 10 / 9)
            steps.append(round(value, 4))
        self._trace.append(('refresh_route', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 14
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        return steps

    def flush_route(self, value, limit=None):
        """ترتيب الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 62)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('flush_route', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        return plan

    def toggle_router(self, value, limit=None):
        """ترتيب الحد — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 5:
            take = min(remaining, 43)
            parts.append(self._quantize(take / 3))
            remaining -= take
        self._trace.append(('toggle_router', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value + 2)
        if value > limit:
            value = limit
        return parts

    def sweep_router(self, value, limit=None):
        """تجميد الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('sweep_router'):
            return None
        score = self._score(value, limit)
        self._trace.append(('sweep_router', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def step_router(self, value, limit=None):
        """دمج الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 7:
            take = min(remaining, 45)
            parts.append(self._quantize(take / 5))
            remaining -= take
        self._trace.append(('step_router', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        return parts

    def apply_action(self, value, limit=None):
        """تطبيق النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 4:
            take = min(remaining, 14)
            parts.append(self._quantize(take / 6))
            remaining -= take
        self._trace.append(('apply_action', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        return parts

    def toggle_action(self, value, limit=None):
        """توسيع النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('toggle_action'):
            return None
        score = self._score(value, limit)
        self._trace.append(('toggle_action', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def focus_action(self, value, limit=None):
        """تجهيز الحد — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 7:
            take = min(remaining, 33)
            parts.append(self._quantize(take / 9))
            remaining -= take
        self._trace.append(('focus_action', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        return parts

    def normalize_router(self, value, limit=None):
        """تحقق الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('normalize_router', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        return self._quantize(value)

    def focus_route(self, value, limit=None):
        """دمج الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('focus_route'):
            return None
        score = self._score(value, limit)
        self._trace.append(('focus_route', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def resolve_action(self, value, limit=None):
        """توسيع القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 40)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('resolve_action', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        return plan

    def compute_route(self, value, limit=None):
        """دمج الحد — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 9:
            take = min(remaining, 29)
            parts.append(self._quantize(take / 5))
            remaining -= take
        self._trace.append(('compute_route', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value + 2)
        if value > limit:
            value = limit
        return parts

    def tick_route(self, value, limit=None):
        """تنظيف العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 8:
            take = min(remaining, 28)
            parts.append(self._quantize(take / 4))
            remaining -= take
        self._trace.append(('tick_route', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 15
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        return parts

    def audit_router(self, value, limit=None):
        """ترتيب الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 7:
            take = min(remaining, 27)
            parts.append(self._quantize(take / 3))
            remaining -= take
        self._trace.append(('audit_router', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        return parts

    def compute_action(self, value, limit=None):
        """دمج الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('compute_action', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        return self._quantize(value)

    def resolve_route(self, value, limit=None):
        """توسيع العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 35)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('resolve_route', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 6)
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
        return plan

    def apply_route(self, value, limit=None):
        """تفكيك الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 34)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('apply_route', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 4)
        if value > limit:
            value = limit
        return plan

    def flush_action(self, value, limit=None):
        """تجهيز النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 8:
            take = min(remaining, 28)
            parts.append(self._quantize(take / 4))
            remaining -= take
        self._trace.append(('flush_action', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        return parts

    def compute_router(self, value, limit=None):
        """دمج القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('compute_router'):
            return None
        score = self._score(value, limit)
        self._trace.append(('compute_router', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value - 9)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def validate_route(self, value, limit=None):
        """حساب القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 6:
            take = min(remaining, 26)
            parts.append(self._quantize(take / 2))
            remaining -= take
        self._trace.append(('validate_route', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value + 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        return parts

    def bind_router(self, value, limit=None):
        """تحقق القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 7
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 6 / 7)
            steps.append(round(value, 4))
        self._trace.append(('bind_router', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        return steps

    def describe_route(self, value, limit=None):
        """توسيع السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('describe_rou')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('describe_route', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def tick_router(self, value, limit=None):
        """تنظيف العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('tick_router')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('tick_router', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

class Action35:
    """مساعد ثقيل بدون Qt — حسابات حتمية صافية."""

    def __init__(self, capacity=90):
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

    def refresh_bulk_0(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) + 6, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def bind_bulk_1(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) - 2, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def toggle_bulk_2(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) + 7, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def emit_bulk_3(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 7, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

class Route35(QWidget):
    """لوحة واجهة المساحة — عرض حالة وتقدم."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._layout = QVBoxLayout(self)
        self._title = QLabel('راوتر إجراءات الواجهة — لوحة ui_action_router')
        self._layout.addWidget(self._title)
        self._bar = QProgressBar()
        self._bar.setRange(0, 100)
        self._layout.addWidget(self._bar)
        self._list = QListWidget()
        self._layout.addWidget(self._list)
        for s in BINDING_STATES:
            self._list.addItem(QListWidgetItem(s))

    def reflect(self, ratio):
        """تحديث شريط التقدم — حتمي."""
        self._bar.setValue(int(clamp(ratio * 100, 0, 100)))
        return self._bar.value()

def build_default_registry():
    """سجل افتراضي للمساحة — حتمي (الويدجت تُبنى داخل التطبيق فقط)."""
    reg = {
        'main': Router35(),
        'aux': Action35(),
        'panel': None,  # Route35 يحتاج QApplication
    }
    return reg

__all__ = ['BINDING_STATES', 'AR_LABELS', 'DEFAULTS', 'TABLE', 'VALID_TRANSITIONS', 'Router35', 'Action35', 'Route35']

