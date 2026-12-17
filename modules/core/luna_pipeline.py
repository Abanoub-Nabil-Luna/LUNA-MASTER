"""luna_pipeline — خط أنابيب مراحل مع تحقق وتحولات متسلسلة.

تنفيذ مراحل بترتيب، توقف عند أول فشل، وتقرير مفصل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class StageResult:
    "نتيجة مرحلة واحدة."

    __slots__ = ("name", "ok", "value", "error")

    def __init__(self, name, ok, value=None, error=None):
        self.name = name
        self.ok = ok
        self.value = value
        self.error = error

    def to_dict(self):
        "تمثيل قاموسي."
        return {"name": self.name, "ok": self.ok, "value": self.value, "error": self.error}


class Pipeline:
    "خط مراحل: كل مرحلة دالة تأخذ قيمة وتعيد قيمة."

    def __init__(self, stages=None):
        self.stages = []
        for stage in stages or []:
            self.add_stage(*stage)

    def add_stage(self, name, func):
        "يضيف مرحلة."
        if not callable(func):
            raise ValueError("stage func must be callable")
        self.stages.append((str(name), func))
        return self

    def run(self, initial):
        "ينفذ الخط كاملًا حتى الفشل."
        value = initial
        results = []
        for name, func in self.stages:
            try:
                value = func(value)
                results.append(StageResult(name, True, value))
            except Exception as exc:
                results.append(StageResult(name, False, None, str(exc)))
                return PipelineReport(results, False)
        return PipelineReport(results, True)

    def run_ignore_errors(self, initial):
        "ينفذ متجاهلًا فشل المراحل الفردية."
        value = initial
        results = []
        for name, func in self.stages:
            try:
                value = func(value)
                results.append(StageResult(name, True, value))
            except Exception as exc:
                results.append(StageResult(name, False, None, str(exc)))
        return PipelineReport(results, all(r.ok for r in results))


class PipelineReport:
    "تقرير تنفيذ خط."

    def __init__(self, results, success):
        self.results = results
        self.success = success

    def failed_stages(self):
        "أسماء المراحل الفاشلة."
        return [r.name for r in self.results if not r.ok]

    def first_error(self):
        "أول خطأ أو None."
        for r in self.results:
            if not r.ok:
                return r.error
        return None

    def final_value(self):
        "آخر قيمة ناجحة."
        out = None
        for r in self.results:
            if r.ok:
                out = r.value
        return out

    def to_dicts(self):
        "كل النتائج قواميس."
        return [r.to_dict() for r in self.results]

    def __bool__(self):
        return self.success


def compose(*funcs):
    "تركيب دوال من اليسار لليمين."
    def composed(x):
        for f in funcs:
            x = f(x)
        return x
    return composed


def conditional_pipeline(condition, true_pipe, false_pipe):
    "يختار خطًا حسب شرط."
    return true_pipe if condition else false_pipe


def map_filter_pipeline(mapper, predicate):
    "خط قياسي: خريطة ثم فلترة."
    def run(items):
        return [mapper(x) for x in items if predicate(x)]
    return run


__all__ = [
    "StageResult", "Pipeline", "PipelineReport", "compose",
    "conditional_pipeline", "map_filter_pipeline",
]
