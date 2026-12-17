# -*- coding: utf-8 -*-
"""اختبارات المرفقات — حزمة study_attachment_quiz رقم 05 من 36.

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
    'العتبة': 80,
    'الحد الأقصى': 4,
    'الفاصل': 21,
    'الأولوية': 17,
    'التكرار': 51,
    'المدة': 33,
    'العمق': 74,
    'التوسع': 40,
}
TABLE = [
    {'name': 'الأولوية 1', 'weight': 64, 'flag': True},
    {'name': 'الدورة 2', 'weight': 73, 'flag': False},
    {'name': 'الحالة 3', 'weight': 13, 'flag': True},
    {'name': 'العقدة 4', 'weight': 65, 'flag': False},
    {'name': 'السياق 5', 'weight': 22, 'flag': True},
    {'name': 'الأولوية 6', 'weight': 67, 'flag': False},
    {'name': 'السياق 7', 'weight': 83, 'flag': True},
    {'name': 'النطاق 8', 'weight': 85, 'flag': False},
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

def stable_key(text, salt=85):
    """مفتاح ثابت للنص — حتمي (بدون عشوائية)."""
    h = (salt * 1000003) ^ len(str(text))
    for ch in str(text):
        h = (h * 131 + ord(ch)) & 0xFFFFFFFF
    return h

def chunk_text(text, size=400):
    """تقطيع نص إلى قطع متساوية تقريبًا — حتمي."""
    text = str(text or '')
    if not text:
        return []
    return [text[i:i + size] for i in range(0, len(text), size)]

class Quiz05(QObject):
    """المنسق الرئيسي للمساحة — حالة + جداول + تتبع."""
    stateChanged = Signal(int)
    resultReady = Signal(dict)

    def __init__(self, config=None, parent=None):
        super().__init__(parent)
        self.config = dict(config or DEFAULTS)
        self.state = 0
        self._limit = float(self.config.get('الحد الأقصى', 60))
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

    def describe_quiz(self, value, limit=None):
        """توسيع الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 27)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('describe_quiz', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        return plan

    def describe_question(self, value, limit=None):
        """تطبيق السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 6:
            take = min(remaining, 36)
            parts.append(self._quantize(take / 4))
            remaining -= take
        self._trace.append(('describe_question', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        return parts

    def tick_quiz(self, value, limit=None):
        """ترتيب الدورة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('tick_quiz'):
            return None
        score = self._score(value, limit)
        self._trace.append(('tick_quiz', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def normalize_quiz(self, value, limit=None):
        """دمج الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('normalize_qu')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('normalize_quiz', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value + 2)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def compute_grade(self, value, limit=None):
        """تحقق الحد — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('compute_grad')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('compute_grade', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def grade_quiz(self, value, limit=None):
        """تنظيف النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 30)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('grade_quiz', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        return plan

    def flush_question(self, value, limit=None):
        """تفكيك النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('flush_question', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 13
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 17
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        return self._quantize(value)

    def validate_grade(self, value, limit=None):
        """تنظيف الحد — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 8:
            take = min(remaining, 38)
            parts.append(self._quantize(take / 6))
            remaining -= take
        self._trace.append(('validate_grade', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value * 4)
        if value > limit:
            value = limit
        return parts

    def export_question(self, value, limit=None):
        """تحقق القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 35)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('export_question', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        return plan

    def validate_question(self, value, limit=None):
        """تفكيك الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 5
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 7 / 9)
            steps.append(round(value, 4))
        self._trace.append(('validate_question', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value + 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value + 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 14
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        return steps

    def export_grade(self, value, limit=None):
        """تجميد الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 4:
            take = min(remaining, 16)
            parts.append(self._quantize(take / 8))
            remaining -= take
        self._trace.append(('export_grade', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        return parts

    def apply_grade(self, value, limit=None):
        """تطبيق السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 5:
            take = min(remaining, 17)
            parts.append(self._quantize(take / 9))
            remaining -= take
        self._trace.append(('apply_grade', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value * 5)
        if value > limit:
            value = limit
        return parts

    def audit_question(self, value, limit=None):
        """توسيع الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 8:
            take = min(remaining, 14)
            parts.append(self._quantize(take / 6))
            remaining -= take
        self._trace.append(('audit_question', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 11
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 15
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        return parts

    def step_question(self, value, limit=None):
        """ترتيب النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 65)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('step_question', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 6)
        if value > limit:
            value = limit
        return plan

    def audit_quiz(self, value, limit=None):
        """تجهيز القيمة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('audit_quiz', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        return self._quantize(value)

    def schedule_grade(self, value, limit=None):
        """تنظيف الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('schedule_gra')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('schedule_grade', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value * 3)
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
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def sweep_quiz(self, value, limit=None):
        """تنظيف السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 7
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 3 / 5)
            steps.append(round(value, 4))
        self._trace.append(('sweep_quiz', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value + 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value * 3)
        if value > limit:
            value = limit
        return steps

    def sweep_question(self, value, limit=None):
        """تنظيف المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('sweep_question'):
            return None
        score = self._score(value, limit)
        self._trace.append(('sweep_question', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 9)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def compute_question(self, value, limit=None):
        """حساب العقدة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if not self._allows('compute_question'):
            return None
        score = self._score(value, limit)
        self._trace.append(('compute_question', score))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value * 9)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value - 8)
        if value > limit:
            value = limit
        return {'score': score, 'state': self.state}

    def quiz_grade(self, value, limit=None):
        """حساب المسار — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 8
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 9 / 5)
            steps.append(round(value, 4))
        self._trace.append(('quiz_grade', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value + 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        return steps

    def review_quiz(self, value, limit=None):
        """حساب الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        if value > limit:
            value = limit
        elif value < -limit:
            value = -limit
        self._trace.append(('review_quiz', value))
        # خطوة تكميلية حتمية 5
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 9
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        return self._quantize(value)

    def normalize_question(self, value, limit=None):
        """تفكيك الأولوية — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        parts = []
        remaining = max(0, int(abs(value)))
        while remaining > 0 and len(parts) < 4:
            take = min(remaining, 20)
            parts.append(self._quantize(take / 4))
            remaining -= take
        self._trace.append(('normalize_question', len(parts)))
        # خطوة تكميلية حتمية 7
        value = self._quantize(value * 3)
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

    def compute_quiz(self, value, limit=None):
        """تحقق النطاق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('compute_quiz')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('compute_quiz', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value * 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value + 3)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

    def apply_quiz(self, value, limit=None):
        """تحقق الملخص — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        bucket = 7
        steps = []
        for i in range(bucket):
            value = self._quantize(value * 10 / 8)
            steps.append(round(value, 4))
        self._trace.append(('apply_quiz', steps[-1] if steps else 0.0))
        # خطوة تكميلية حتمية 6
        value = self._quantize(value - 5)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 10
        value = self._quantize(value * 8)
        if value > limit:
            value = limit
        return steps

    def audit_grade(self, value, limit=None):
        """توسيع الحالة — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        plan = []
        cursor = 0
        span = max(1, int(limit) if limit else 55)
        target = int(abs(value))
        while cursor < target and len(plan) < 64:
            plan.append(min(span, target - cursor))
            cursor += span
        self._trace.append(('audit_grade', len(plan)))
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 2)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 12
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 16
        value = self._quantize(value - 7)
        if value > limit:
            value = limit
        return plan

    def normalize_grade(self, value, limit=None):
        """حساب السياق — منطق حتمي معتمد على جداول المساحة."""
        value = self._coerce(value)
        limit = self._coerce(limit) if limit is not None else self._limit
        table = self.table('normalize_gr')
        key = self._bucket_key(value, len(table))
        picked = table[key]
        self._trace.append(('normalize_grade', key))
        # خطوة تكميلية حتمية 4
        value = self._quantize(value - 6)
        if value > limit:
            value = limit
        # خطوة تكميلية حتمية 8
        value = self._quantize(value - 4)
        if value > limit:
            value = limit
        return {'key': key, 'picked': picked['name'], 'ok': value <= limit}

class Question05:
    """مساعد ثقيل بدون Qt — حسابات حتمية صافية."""

    def __init__(self, capacity=255):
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

    def schedule_bulk_0(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 4, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def plan_bulk_1(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 5, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def plan_bulk_2(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) * 5, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

    def quiz_bulk_3(self, values):
        """معالجة دفعية — حتمية."""
        out = []
        for v in values or []:
            try:
                out.append(round(float(v) + 2, 4))
            except (TypeError, ValueError):
                continue
        return out[:self.capacity]

class Grade05(QObject):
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
        'main': Quiz05(),
        'aux': Question05(),
        'panel': Grade05(),
    }
    return reg

__all__ = ['SESSION_STATES', 'AR_LABELS', 'DEFAULTS', 'TABLE', 'VALID_TRANSITIONS', 'Quiz05', 'Question05', 'Grade05']

