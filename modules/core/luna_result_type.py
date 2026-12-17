"""luna_result_type — نوع نتيجة نجاح/فشل بأسلوب وظيفي آمن.

تغليف أخطاء بلا استثناءات مع تركيب عملي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class Ok:
    "نتيجة نجاح تحمل قيمة."

    __slots__ = ("value",)

    def __init__(self, value):
        self.value = value

    def is_ok(self):
        "نجاح؟"
        return True

    def is_err(self):
        "فشل؟"
        return False

    def unwrap(self):
        "القيمة مباشرة."
        return self.value

    def unwrap_or(self, _default):
        "القيمة أو الافتراضي."
        return self.value

    def map(self, func):
        "يحول القيمة."
        return Ok(func(self.value))

    def map_err(self, _func):
        "لا تأثير على النجاح."
        return self

    def and_then(self, func):
        "يسلسل دالة تعيد نتيجة."
        return func(self.value)

    def or_else(self, _func):
        "لا تأثير على النجاح."
        return self

    def __eq__(self, other):
        return isinstance(other, Ok) and self.value == other.value

    def __repr__(self):
        return "Ok(" + repr(self.value) + ")"


class Err:
    "نتيجة فشل تحمل رسالة أو خطأ."

    __slots__ = ("error",)

    def __init__(self, error):
        self.error = error

    def is_ok(self):
        "نجاح؟"
        return False

    def is_err(self):
        "فشل؟"
        return True

    def unwrap(self):
        "يرفع خطأ القيمة المطلوبة."
        raise ValueError("called unwrap on Err: " + str(self.error))

    def unwrap_or(self, default):
        "الافتراضي عند الفشل."
        return default

    def map(self, _func):
        "لا تأثير على الفشل."
        return self

    def map_err(self, func):
        "يحول الخطأ."
        return Err(func(self.error))

    def and_then(self, _func):
        "لا تأثير على الفشل."
        return self

    def or_else(self, func):
        "يسلسل معالجة الفشل."
        return func(self.error)

    def __eq__(self, other):
        return isinstance(other, Err) and self.error == other.error

    def __repr__(self):
        return "Err(" + repr(self.error) + ")"


def attempt(func, *args, **kwargs):
    "يحوّل استدعاءً قد يرمي إلى نتيجة."
    try:
        return Ok(func(*args, **kwargs))
    except Exception as exc:
        return Err(str(exc))


def collect(results):
    "يجمع قائمة نتائج إلى نتيجة قائمة أو أول فشل."
    values = []
    for r in results:
        if r.is_err():
            return r
        values.append(r.unwrap())
    return Ok(values)


def partition(results):
    "يفصل النجاحات عن الفشلات."
    oks = []
    errs = []
    for r in results:
        (oks if r.is_ok() else errs).append(r)
    return oks, errs


def sequence_dict(results_by_key):
    "قاموس نتائج إلى نتيجة قاموس."
    out = {}
    for key, r in results_by_key.items():
        if r.is_err():
            return r
        out[key] = r.unwrap()
    return Ok(out)


def first_ok(results):
    "أول نتيجة ناجحة أو آخر فشل."
    last = None
    for r in results:
        if r.is_ok():
            return r
        last = r
    return last if last is not None else Err("empty results")


__all__ = [
    "Ok", "Err", "attempt", "collect", "partition",
    "sequence_dict", "first_ok",
]
