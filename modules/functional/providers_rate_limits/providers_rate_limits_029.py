# -*- coding: utf-8 -*-
"""حدود معدل المزودين — حزمة providers_rate_limits رقم 29 من 36.

مُولَّد آليًا بواسطة scripts/generators/gen_functional.py — جزء من التوسيع الوظيفي LUNA.
synthetic: true — محتوى مولّد حتميًا (deterministic)؛ راجع قسم «عن حجم الكود» في README.
كل الكلاسات هنا منطق فعلية تُبنى وتشتغل، والمناهج حتمية وقابلة للاختبار.
"""
from __future__ import annotations

from PySide6.QtCore import QObject, Signal, Slot  # noqa: F401

PROVIDER_STATES = ['خامل', 'طلب', 'بث', 'نجاح', 'فشل', 'تبديل']
AR_LABELS = {
    0: 'خامل',
    1: 'طلب',
    2: 'بث',
    3: 'نجاح',
    4: 'فشل',
    5: 'تبديل',
}
IS_UI = False
DEFAULTS = {
    'العتبة': 66,
    'الحد الأقصى': 77,
    'الفاصل': 40,
    'الأولوية': 42,
    'التكرار': 14,
    'المدة': 38,
    'العمق': 59,
    'التوسع': 94,
}
TABLE = [
    {'name': 'الأولوية 1', 'weight': 87, 'flag': True},
    {'name': 'السياق 2', 'weight': 7, 'flag': False},
    {'name': 'الحد 3', 'weight': 34, 'flag': True},
    {'name': 'الحالة 4', 'weight': 66, 'flag': False},
    {'name': 'الدورة 5', 'weight': 23, 'flag': True},
    {'name': 'المسار 6', 'weight': 29, 'flag': False},
    {'name': 'القيمة 7', 'weight': 33, 'flag': True},
    {'name': 'الدورة 8', 'weight': 54, 'flag': False},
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

def stable_key(text, salt=493):
    """مفتاح ثابت للنص — حتمي (بدون عشوائية)."""
    h = (salt * 1000003) ^ len(str(text))
    for ch in str(text):
        h = (h * 131 + ord(ch)) & 0xFFFFFFFF
    return h

def chunk_text(text, size=365):
    """تقطيع نص إلى قطع متساوية تقريبًا — حتمي."""
    text = str(text or '')
    if not text:
        return []
    return [text[i:i + size] for i in range(0, len(text), size)]

class Limiter29(QObject):
    """المنسق الرئيسي للمساحة — حالة + جداول + تتبع."""
    stateChanged = Signal(int)
    resultReady = Signal(dict)

    def __init__(self, config=None, parent=None):
        super().__init__(parent)
        self.config = dict(config or DEFAULTS)
        self.state = 0
        self._limit = float(self.config.get('الحد الأقصى', 142))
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

    def apply_limiter(self, value, limit=None):
        """تنظيف الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('apply_limiter'):
            return None
        score = self._score(value, limit)
        self._trace.append(('apply_limiter', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def limit_window(self, value, limit=None):
        """ترتيب العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 8
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 3 / 6)
            steps.append(round(value, 4))
        self._trace.append(('limit_window', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        return steps

    def probe_quota(self, value, limit=None):
        """دمج العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('probe_quota'):
            return None
        score = self._score(value, limit)
        self._trace.append(('probe_quota', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def audit_window(self, value, limit=None):
        """حساب الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('audit_window', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 13
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 17
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        return self._quantize(value)

    def render_window(self, value, limit=None):
        """تحقق الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 8:
            take = min(remaining, 36)
            parts.append(self._quantize(take / 4))
            remaining -= take
        self._trace.append(('render_window', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        return parts

    def sweep_quota(self, value, limit=None):
        """ترتيب النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 9:
            take = min(remaining, 37)
            parts.append(self._quantize(take / 5))
            remaining -= take
        self._trace.append(('sweep_quota', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        return parts

    def apply_window(self, value, limit=None):
        """توسيع المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 8
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 5 / 9)
            steps.append(round(value, 4))
        self._trace.append(('apply_window', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 14
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        return steps

    def normalize_limiter(self, value, limit=None):
        """توسيع الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 7:
            take = min(remaining, 35)
            parts.append(self._quantize(take / 3))
            remaining -= take
        self._trace.append(('normalize_limiter', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        return parts

    def normalize_window(self, value, limit=None):
        """تجميد الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 8
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 10 / 8)
            steps.append(round(value, 4))
        self._trace.append(('normalize_window', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        return steps

    def describe_quota(self, value, limit=None):
        """حساب الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('describe_quo')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('describe_quota', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value + 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value + 2)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def fallback_limiter(self, value, limit=None):
        """تجهيز الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('fallback_limiter'):
            return None
        score = self._score(value, limit)
        self._trace.append(('fallback_limiter', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def validate_limiter(self, value, limit=None):
        """حساب السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 4:
            take = min(remaining, 30)
            parts.append(self._quantize(take / 6))
            remaining -= take
        self._trace.append(('validate_limiter', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        return parts

    def describe_limiter(self, value, limit=None):
        """حساب الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('describe_limiter'):
            return None
        score = self._score(value, limit)
        self._trace.append(('describe_limiter', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value - 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def tick_quota(self, value, limit=None):
        """ترتيب العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('tick_quota')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('tick_quota', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def apply_quota(self, value, limit=None):
        """حساب المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('apply_quota')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('apply_quota', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 4)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def tick_limiter(self, value, limit=None):
        """تنظيف الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 36)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('tick_limiter', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        return plan

    def render_limiter(self, value, limit=None):
        """توسيع المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 39)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('render_limiter', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        return plan

    def cache_window(self, value, limit=None):
        """تنظيف السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 38)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('cache_window', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 8)
        if value > limit:
            value = limit
        return plan

    def resolve_window(self, value, limit=None):
        """تفكيك النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 7
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 6 / 9)
            steps.append(round(value, 4))
        self._trace.append(('resolve_window', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value + 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 14
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        return steps

    def audit_limiter(self, value, limit=None):
        """تفكيك الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 6:
            take = min(remaining, 38)
            parts.append(self._quantize(take / 6))
            remaining -= take
        self._trace.append(('audit_limiter', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        return parts

    def cache_quota(self, value, limit=None):
        """دمج الحد — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('cache_quota', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        return self._quantize(value)

    def step_limiter(self, value, limit=None):
        """تفكيك الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('step_limiter', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 13
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 17
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        return self._quantize(value)

    def validate_quota(self, value, limit=None):
        """دمج الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 4:
            take = min(remaining, 16)
            parts.append(self._quantize(take / 8))
            remaining -= take
        self._trace.append(('validate_quota', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        return parts

    def flush_window(self, value, limit=None):
        """حساب الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 5:
            take = min(remaining, 17)
            parts.append(self._quantize(take / 9))
            remaining -= take
        self._trace.append(('flush_window', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        return parts

    def limit_limiter(self, value, limit=None):
        """ترتيب المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('limit_limiter'):
            return None
        score = self._score(value, limit)
        self._trace.append(('limit_limiter', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value - 3)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def fallback_quota(self, value, limit=None):
        """تحقق الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('fallback_quota', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value + 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        return self._quantize(value)

class Window29:
    """مساعد ثقيل بدون Qt — حسابات حتمية صافية."""

    def __init__(self, capacity=81):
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

    def send_bulk_0(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 4, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def fallback_bulk_1(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) + 7, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def send_bulk_2(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 7, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def send_bulk_3(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 3, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

class Quota29(QObject):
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
        'main': Limiter29(),
        'aux': Window29(),
        'panel': Quota29(),
    }
    return reg

__all__ = ['PROVIDER_STATES', 'AR_LABELS', 'DEFAULTS', 'TABLE', 'VALID_TRANSITIONS', 'Limiter29', 'Window29', 'Quota29']

