# -*- coding: utf-8 -*-
"""وحدة LUNA — قواعد ضغط الترقيم المكرر (luna_punctuation_collapse_rules).

توحّد علامات الترقيم المتكررة في النصوص القادمة من المستخدم أو من
نسخ ولصق: "!!!" تصير "!"، و"..." تصير "…" حسب قواعد صريحة، دون
المساس بالحروف أو الأرقام أو المسافات.

العقد:
- المدخل نص واحد (str) وحد تشغيل صحيح ≥ 1؛ لا ساعة ولا عشوائية.
- الضغط يشمل علامات PUNCT_MARKS فقط ولا يغير أي محرف آخر.
- حد أقل من 1 أو نوع غير نصي يرفع PunctuationError برسالة عربية.
- النص الفارغ مسموح: الناتج نص فارغ.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["PunctuationError", "PUNCT_MARKS", "normalize_ellipsis", "collapse_marks", "collapse_all"]


class PunctuationError(ValueError):
    """خطأ قواعد الترقيم — الرسائل عربية للمستخدم."""


# علامات الترقيم الخاضعة لقاعدة الضغط.
PUNCT_MARKS = frozenset("!?؟.،؛:-…")


def _require_text(text) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(text, str):
        raise PunctuationError("النص يجب أن يكون من نوع str، ووصل: " + type(text).__name__)


def _require_max_run(max_run) -> None:
    """يفرض حد تشغيل صحيحًا 1 على الأقل."""
    if not isinstance(max_run, int) or isinstance(max_run, bool):
        raise PunctuationError("حد التشغيل يجب أن يكون عددًا صحيحًا")
    if max_run < 1:
        raise PunctuationError("حد التشغيل يجب أن يكون 1 على الأقل، ووصل: " + str(max_run))


def normalize_ellipsis(text: str) -> str:
    """يحوّل سلسلة نقاط من 3 فأكثر إلى محرف الحذف "…".

    أمثلة:
    - "انتظر..." تصير "انتظر…".
    - نقطتان ".." تبقيان كما هما.

    العقد: النقطة الواحدة والمزدوجة لا تُمسّان؛ وكل سلسلة ≥ 3 تصير
    محرف حذف واحدًا بالضبط.
    """
    _require_text(text)
    if not text:
        return ""
    out = []
    run = 0
    for ch in text:
        if ch == ".":
            run += 1
            continue
        if run >= 3:
            out.append("…")
        else:
            out.append("." * run)
        run = 0
        out.append(ch)
    if run >= 3:
        out.append("…")
    else:
        out.append("." * run)
    return "".join(out)


def collapse_marks(text: str, max_run: int = 1) -> str:
    """يضغط تكرار كل علامة ترقيم متتابعة إلى max_run كحد أقصى.

    أمثلة:
    - "رائع!!!" بحد 1 تصير "رائع!".
    - "!!؟؟" تصير "!؟" لأن العلامتين مختلفتان.

    العقد: السلاسل الأقصر أو المساوية للحد تبقى كما هي؛ والحروف
    والأرقام والمسافات لا تُضغط أبدًا.
    """
    _require_text(text)
    _require_max_run(max_run)
    if not text:
        return ""
    out = []
    run_char = ""
    run_len = 0
    for ch in text:
        if ch in PUNCT_MARKS and ch == run_char:
            run_len += 1
        else:
            run_char = ch
            run_len = 1
        if run_len <= max_run:
            out.append(ch)
    return "".join(out)


def collapse_all(text: str, max_run: int = 1) -> str:
    """يطبق توحيد الحذف ثم ضغط العلامات بالترتيب.

    العقد: النتيجة تساوي collapse_marks(normalize_ellipsis(text), max_run)؛
    والتطبيق مرتين يعطي نفس النتيجة (خاصية الاطمئنان).
    """
    _require_text(text)
    _require_max_run(max_run)
    return collapse_marks(normalize_ellipsis(text), max_run)

