# -*- coding: utf-8 -*-
"""وحدة LUNA — تطبيع التطويل العربي (luna_tatweel_normalizer).

يحدث التطويل (ـ U+0640) كثيرًا في النصوص المزخرفة ويفسد المطابقة والبحث.
هذه الوحدة تزيله وتعرض إحصاءه، وتضغط تكرار الحروف المتتابعة الزائد بقاعدة
صريحة قابلة للفحص، دون المساس بباقي النص.

العقد:
- المدخل نص واحد (str)؛ لا ساعة ولا عشوائية ولا إدخال/إخراج.
- الناتج حتمي: نفس المدخل والمعاملات تعطي نفس المخرج دائمًا.
- القيم غير النصية ترفع TatweelError برسالة عربية، وقيمة max_run أقل من 1
  أو غير صحيحة تُرفض أيضًا.
- النص الفارغ مسموح: الناتج نص فارغ بدون أخطاء.
- offscreen بالكامل: بلا واجهات ولا عمليات نظام ولا ملفات.
"""

from typing import Dict

__all__ = ["TatweelError", "TATWEEL", "remove_tatweel", "tatweel_stats", "has_tatweel", "collapse_letter_runs"]


class TatweelError(ValueError):
    """خطأ قواعد التطويل — الرسائل عربية للمستخدم."""


# حرف التطويل العربي.
TATWEEL = "ـ"


def _require_text(text) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(text, str):
        raise TatweelError("المدخل يجب أن يكون نصًا، ووصل من نوع غير صالح: " + type(text).__name__)


def remove_tatweel(text: str) -> str:
    """يزيل كل حروف التطويل من النص ويُبقي باقي الحروف كما هي.

    أمثلة:
    - "رائــــع" تصير "رائع".
    - نص من حروف تطويل فقط يعطي نصًا فارغًا.

    العقد: الناتج لا يحتوي TATWEEL؛ وطوله = طول المدخل ناقص عدد التطويل.
    """
    _require_text(text)
    if not text:
        return ""
    return "".join(ch for ch in text if ch != TATWEEL)


def tatweel_stats(text: str) -> Dict[str, int]:
    """يعرض إحصاء الإزالة: الطول قبل وبعد وعدد حروف التطويل المزالة.

    العقد: before - after = removed؛ وafter يساوي طول remove_tatweel(text).
    """
    _require_text(text)
    cleaned = remove_tatweel(text)
    return {
        "before": len(text),
        "after": len(cleaned),
        "removed": len(text) - len(cleaned),
    }


def has_tatweel(text: str) -> bool:
    """يفحص وجود حرف تطويل واحد على الأقل.

    العقد: النتيجة تساوي (tatweel_stats(text)["removed"] > 0).
    """
    _require_text(text)
    return TATWEEL in text


def collapse_letter_runs(text: str, max_run: int = 2) -> str:
    """يضغط تكرار الحرف الواحد المتتابع إلى max_run كحد أقصى.

    أمثلة:
    - "ااااا" بحد 2 تصير "اا".
    - "سلام" تبقى "سلام" لأن كل سلسلة أقصر من الحد.

    العقد: أي سلسلة من حرف واحد مكرر أكثر من max_run تُقص إلى max_run
    بالضبط؛ والسلاسل الأقصر أو المساوية تبقى كما هي؛ وmax_run أقل من 1
    أو غير صحيح مرفوض.
    """
    _require_text(text)
    if not isinstance(max_run, int) or isinstance(max_run, bool):
        raise TatweelError("max_run يجب أن يكون عددًا صحيحًا")
    if max_run < 1:
        raise TatweelError("max_run يجب أن يكون 1 على الأقل، ووصل: " + str(max_run))
    if not text:
        return ""
    result = []
    run_char = ""
    run_len = 0
    for ch in text:
        if ch == run_char:
            run_len += 1
        else:
            run_char = ch
            run_len = 1
        if run_len <= max_run:
            result.append(ch)
    return "".join(result)

