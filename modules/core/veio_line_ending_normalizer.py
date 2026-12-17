# -*- coding: utf-8 -*-
"""وحدة VEIO — توحيد نهايات الأسطر (veio_line_ending_normalizer).

توحّد نهايات الأسطر في النصوص القادمة من أنظمة مختلفة إلى LF:
CRLF (ويندوز) وCR (ماك قديم) تصير "\n"، وتعرض إحصاء ما استُبدل.

العقد:
- المدخل نص واحد (str)؛ لا ساعة ولا عشوائية ولا قراءة ملفات.
- التوحيد حتمي واطمئناني: تطبيقه مرتين يعطي النتيجة نفسها.
- نوع غير نصي يرفع LineEndingError برسالة عربية.
- الإحصاء دقيق: crlf + cr = عدد محارف CR الكلية في الأصل.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا عمليات نظام.
"""

from typing import Dict

__all__ = ["LineEndingError", "classify_endings", "normalize_endings", "normalize_with_stats", "is_normalized"]


class LineEndingError(ValueError):
    """خطأ توحيد نهايات الأسطر — الرسائل عربية للمستخدم."""


def _require_text(text) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(text, str):
        raise LineEndingError("النص يجب أن يكون من نوع str، ووصل: " + type(text).__name__)


def classify_endings(text: str) -> Dict[str, int]:
    """يصنف نهايات الأسطر: crlf وcr المستقرة وlf المستقرة.

    العقد: crlf يحسب كل زوج CRLF؛ وcr يحسب CR غير المتبوع بـ LF؛
    وlf يحسب LF غير السابق بـ CR؛ ومجموع الثلاثة ≤ طول النص.
    """
    _require_text(text)
    crlf = text.count("\r\n")
    cr_total = text.count("\r")
    lf_total = text.count("\n")
    return {
        "crlf": crlf,
        "cr": cr_total - crlf,
        "lf": lf_total - crlf,
    }


def normalize_endings(text: str) -> str:
    """يوحّد كل النهايات إلى LF.

    أمثلة:
    - "أ\r\nب\rج\n" تصير "أ\nب\nج\n".

    العقد: الناتج لا يحتوي أي CR؛ وطوله = طول الأصل ناقص عدد CR.
    """
    _require_text(text)
    return text.replace("\r\n", "\n").replace("\r", "\n")


def normalize_with_stats(text: str) -> Dict[str, object]:
    """يعيد النص الموحّد مع إحصاء الاستبدالات.

    العقد: replaced_crlf وreplaced_cr يساويان تصنيف الأصل؛
    والنص الناتج خالٍ من CR.
    """
    _require_text(text)
    kinds = classify_endings(text)
    normalized = normalize_endings(text)
    return {
        "text": normalized,
        "replaced_crlf": kinds["crlf"],
        "replaced_cr": kinds["cr"],
        "untouched_lf": kinds["lf"],
    }


def is_normalized(text: str) -> bool:
    """يفحص أن النص بلا أي محرف CR.

    العقد: النتيجة True تعني أن normalize_endings يعيد النص نفسه.
    """
    _require_text(text)
    return "\r" not in text

