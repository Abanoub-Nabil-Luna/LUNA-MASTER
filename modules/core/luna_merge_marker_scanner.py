# -*- coding: utf-8 -*-
"""وحدة LUNA — كاشف علامات تعارض الدمج (luna_merge_marker_scanner).

يفحص نصًا (ملف مصدر مثلاً) بحثًا عن علامات تعارض الدمج القياسية:
<<<<<<< و======= و>>>>>>>، ويعرض مواضعها ويحكم على توازن الكتل —
كل ذلك على نص ممرر فقط، بلا قراءة ملفات.

العقد:
- العلامة البادئة والخاتمة تقبل تسمية بعدها (مثل HEAD)، والفاصلة
  الوسطى يجب أن تكون "=======" وحدها في السطر.
- التوازن: كل بداية يتبعها فاصل ثم نهاية بالترتيب؛ أي خروج عن
  الترتيب يجعل balanced=False مع سبب عربي.
- نوع غير نصي يرفع MergeMarkerError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا عمليات نظام.
"""

from typing import Dict, List, Optional

__all__ = ["MergeMarkerError", "MARKER_START", "MARKER_SEP", "MARKER_END", "scan_markers", "has_conflicts", "validate_blocks"]


class MergeMarkerError(ValueError):
    """خطأ كاشف علامات الدمج — الرسائل عربية للمستخدم."""


MARKER_START = "<<<<<<<"
MARKER_SEP = "======="
MARKER_END = ">>>>>>>"


def _require_text(text) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(text, str):
        raise MergeMarkerError("النص يجب أن يكون من نوع str، ووصل: " + type(text).__name__)


def scan_markers(text: str) -> Dict[str, List[int]]:
    """يعرض أرقام أسطر كل نوع علامة (تبدأ من 1).

    العقد: البدايات والنهايات تُحسب حتى لو تبعتها تسمية؛ والفواصل
    تحصر في السطر الذي يساوي "=======" تمامًا بعد الشذيب.
    """
    _require_text(text)
    starts: List[int] = []
    seps: List[int] = []
    ends: List[int] = []
    for number, line in enumerate(text.split("\n"), start=1):
        stripped = line.strip()
        if stripped.startswith(MARKER_START):
            starts.append(number)
        elif stripped == MARKER_SEP:
            seps.append(number)
        elif stripped.startswith(MARKER_END):
            ends.append(number)
    return {"starts": starts, "seps": seps, "ends": ends}


def has_conflicts(text: str) -> bool:
    """يفحص وجود أي علامة بداية تعارض.

    العقد: النتيجة True تعني أن scan_markers أعاد قائمة starts غير فارغة.
    """
    _require_text(text)
    return len(scan_markers(text)["starts"]) > 0


def validate_blocks(text: str) -> Dict[str, object]:
    """يحكم على توازن كتل التعارض بآلة حالات بسيطة.

    أمثلة:
    - بلا علامات: balanced=True بلا مشكلة.
    - بداية بلا نهاية: balanced=False وسبب "بداية بلا نهاية".

    العقد: الترتيب الصحيح بداية ثم فاصل ثم نهاية؛ أي خطأ في الترتيب
    يوقف الفحص عند أول مشكلة مع رقم السطر.
    """
    _require_text(text)
    state = "outside"
    problem: Optional[str] = None
    problem_line: Optional[int] = None
    for number, line in enumerate(text.split("\n"), start=1):
        stripped = line.strip()
        if stripped.startswith(MARKER_START):
            if state != "outside":
                problem = "بداية داخل كتلة قائمة"
                problem_line = number
                break
            state = "in_start"
        elif stripped == MARKER_SEP:
            if state != "in_start":
                problem = "فاصل بلا بداية"
                problem_line = number
                break
            state = "in_sep"
        elif stripped.startswith(MARKER_END):
            if state != "in_sep":
                problem = "نهاية بلا فاصل أو بداية"
                problem_line = number
                break
            state = "outside"
    if problem is None and state != "outside":
        problem = "بداية أو فاصل بلا نهاية"
        problem_line = None
    return {"balanced": problem is None, "problem": problem, "problem_line": problem_line}
