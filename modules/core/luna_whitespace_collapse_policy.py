# -*- coding: utf-8 -*-
"""وحدة LUNA — سياسة ضغط المسافات الداخلية (luna_whitespace_collapse_policy).

يضغط تتابعات المسافات والجدوال الداخلية في كل سطر إلى مسافة واحدة،
مع الحفاظ على الإزاحة البادئة كما هي تمامًا — قاعدة تحضير نصوص للعرض
والبحث دون المساس ببنية الإزاحة.

العقد:
- الإزاحة البادئة (قبل أول محرف غير فراغي) تبقى حرفيًا كما هي.
- أي تتابع فراغي بعد أول محرف يصير مسافة واحدة، بما في ذلك التتابع
  الطرفي في نهاية السطر.
- نوع غير نصي يرفع WhitespaceError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict

__all__ = ["WhitespaceError", "collapse_spaces", "collapse_with_stats", "is_collapsed"]


class WhitespaceError(ValueError):
    """خطأ سياسة ضغط المسافات — الرسائل عربية للمستخدم."""


_WS = " \t"


def _require_text(text) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(text, str):
        raise WhitespaceError("النص يجب أن يكون من نوع str، ووصل: " + type(text).__name__)


def _collapse_line(line: str):
    """يضغط فراغات سطر واحد ويُرجع (السطر الجديد، التتابعات، المحارف المزالة)."""
    first_content = 0
    while first_content < len(line) and line[first_content] in _WS:
        first_content += 1
    leading = line[:first_content]
    rest = line[first_content:]
    if not rest:
        return leading, 0, 0
    out = []
    runs = 0
    removed = 0
    in_ws = False
    for ch in rest:
        if ch in _WS:
            if not in_ws:
                out.append(" ")
                runs += 1
                in_ws = True
            else:
                removed += 1
        else:
            out.append(ch)
            in_ws = False
    return leading + "".join(out), runs, removed


def collapse_spaces(text: str) -> str:
    """يضغط المسافات الداخلية لكل سطر مع حفظ الإزاحة البادئة.

    أمثلة:
    - "أ   ب" تصير "أ ب".
    - "   إزاحة   داخلية" تصير "   إزاحة داخلية" بالإزاحة نفسها.

    العقد: تطبيق الدالة مرتين يعطي النتيجة نفسها؛ وعدد الأسطر لا
    يتغير أبدًا.
    """
    _require_text(text)
    if not text:
        return ""
    out_lines = []
    for line in text.split("\n"):
        collapsed, _runs, _removed = _collapse_line(line)
        out_lines.append(collapsed)
    return "\n".join(out_lines)


def collapse_with_stats(text: str) -> Dict[str, object]:
    """يضغط ويعرض إحصاء التتابعات والمحارف المزالة.

    العقد: runs_collapsed مجموع التتابعات المصطدمة عبر كل الأسطر؛
    وchars_removed مجموع المحارف الزائدة؛ والنص الناتج يساوي
    collapse_spaces(text).
    """
    _require_text(text)
    total_runs = 0
    total_removed = 0
    out_lines = []
    for line in text.split("\n"):
        collapsed, runs, removed = _collapse_line(line)
        total_runs += runs
        total_removed += removed
        out_lines.append(collapsed)
    return {
        "text": "\n".join(out_lines),
        "runs_collapsed": total_runs,
        "chars_removed": total_removed,
    }


def is_collapsed(text: str) -> bool:
    """يفحص أن كل الأسطر مضغوطة أصلًا.

    العقد: النتيجة True تعني أن collapse_spaces يعيد النص نفسه.
    """
    _require_text(text)
    return collapse_spaces(text) == text
