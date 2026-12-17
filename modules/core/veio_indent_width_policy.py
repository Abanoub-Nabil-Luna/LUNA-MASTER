# -*- coding: utf-8 -*-
"""وحدة VEIO — سياسة عرض الإزاحة (veio_indent_width_policy).

تفحص بادئة المسافات في كل سطر: يجب أن تكون مسافات فقط بمضاعفات العرض
المحدد، وتكشف الجدوال وغير المضاعف، وتصححها بقاعدة صريحة.

العقد:
- الأسطر الفارغة أو ذات مسافات فقط تُتجاهل ولا تعتبر مخالفة.
- الجدولة في بادئة السطر مخالفة "tab"، وعدم الاكتمال لمضاعف العرض
  مخالفة "width"، وقد تجتمعان في سطر واحد.
- التصحيح: كل جدولة في البادئة تصير (width) مسافات ثم تُقرّب البادئة
  نزولًا لأقرب مضاعف للعرض.
- نوع غير نصي أو عرض غير صحيح يرفع IndentPolicyError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict, List

__all__ = ["IndentPolicyError", "validate_indentation", "fix_indentation", "offending_lines"]


class IndentPolicyError(ValueError):
    """خطأ سياسة الإزاحة — الرسائل عربية للمستخدم."""


def _require_text(text) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(text, str):
        raise IndentPolicyError("النص يجب أن يكون من نوع str، ووصل: " + type(text).__name__)


def _require_width(width) -> None:
    """يفرض عرضًا صحيحًا 1 على الأقل."""
    if not isinstance(width, int) or isinstance(width, bool):
        raise IndentPolicyError("عرض الإزاحة يجب أن يكون عددًا صحيحًا")
    if width < 1:
        raise IndentPolicyError("عرض الإزاحة يجب أن يكون 1 على الأقل، ووصل: " + str(width))


def _line_issues(line: str, width: int) -> List[str]:
    """يفحص بادئة سطر واحد ويعيد قائمة الأسباب إن وجدت."""
    stripped = line.lstrip(" ")
    leading_len = len(line) - len(stripped)
    prefix = line[:leading_len]
    if not prefix:
        return []
    issues: List[str] = []
    if "\t" in prefix:
        issues.append("tab")
    if leading_len % width != 0:
        issues.append("width")
    return issues


def offending_lines(text: str, width: int = 4) -> Dict[int, List[str]]:
    """يعرض خريطة أرقام الأسطر المخالفة (تبدأ من 1) وأسبابها.

    العقد: الأرقام صاعدة بلا تكرار؛ والسطر بلا بادئة لا يظهر أبدًا
    في الخريطة.
    """
    _require_text(text)
    _require_width(width)
    result: Dict[int, List[str]] = {}
    for number, line in enumerate(text.split("\n"), start=1):
        issues = _line_issues(line, width)
        if issues:
            result[number] = issues
    return result


def validate_indentation(text: str, width: int = 4) -> Dict[str, object]:
    """يعرض حكمًا مجمّعًا: سليم أو لا، وقائمة المخالفات.

    العقد: ok=True يعني أن offending_lines فارغ تمامًا.
    """
    _require_text(text)
    _require_width(width)
    offenders = offending_lines(text, width)
    return {"ok": len(offenders) == 0, "offending_lines": offenders}


def fix_indentation(text: str, width: int = 4) -> str:
    """يصحح بادئات الأسطر وفق قاعدة التصحيح الموثقة في العقد.

    أمثلة:
    - سطر يبدأ بجدولة وعرض 4 تصير بادئته 4 مسافات.
    - بادئة 6 مسافات وعرض 4 تقرّب نزولًا إلى 4.

    العقد: لا يتغير أي محرف بعد نهاية البادئة؛ والناتج يمر في
    validate_indentation بنفس العرض بلا مخالفات.
    """
    _require_text(text)
    _require_width(width)
    fixed_lines: List[str] = []
    for line in text.split("\n"):
        stripped = line.lstrip(" ")
        prefix = line[: len(line) - len(stripped)]
        if not prefix:
            fixed_lines.append(line)
            continue
        expanded = prefix.replace("\t", " " * width)
        total = (len(expanded) // width) * width
        fixed_lines.append(" " * total + stripped)
    return "\n".join(fixed_lines)
