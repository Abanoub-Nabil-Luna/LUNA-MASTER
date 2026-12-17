# -*- coding: utf-8 -*-
"""وحدة VEIO — سياسة تنظيف الملفات المؤقتة (veio_temp_file_cleanup_policy).

تقرر حذف أو إبقاء كل ملف مؤقت بحسب نمط اسمه وعمره بالدقائق (عمر
ممرر فقط بلا ساعة): الأنماط المؤقتة هي الأسماء التي تبدأ بـ "tmp_"
أو تنتهي بـ ".tmp"، وما دون الحد الأدنى للعمر يبقى.

العقد:
- كل مدخل قاموس فيه name (نص غير فارغ) وage_minutes (عدد صحيح ≥ 0).
- القرار حتمي: نفس المدخل والحد يعطيان نفس القرار ونفس السبب.
- الأسباب الثابتة: stale_temp للحذف، وnot_temp أو too_young للإبقاء.
- نوع ناقص أو غير صحيح يرفع CleanupError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا ساعة حقيقية.
"""

from typing import Dict, List

__all__ = ["CleanupError", "TEMP_PREFIX", "TEMP_SUFFIX", "decide_entry", "decide_batch"]


class CleanupError(ValueError):
    """خطأ سياسة التنظيف — الرسائل عربية للمستخدم."""


TEMP_PREFIX = "tmp_"
TEMP_SUFFIX = ".tmp"


def _require_age(age, name: str = "العمر") -> None:
    """يفرض عمرًا صحيحًا غير سالب."""
    if not isinstance(age, int) or isinstance(age, bool):
        raise CleanupError("قيمة " + name + " يجب أن تكون عددًا صحيحًا")
    if age < 0:
        raise CleanupError("قيمة " + name + " لا يمكن أن تكون سالبة")


def _require_entry(entry) -> None:
    """يفرض شكل المدخل: قاموس باسم نصي غير فارغ وعمر صحيح."""
    if not isinstance(entry, dict):
        raise CleanupError("المدخل يجب أن يكون قاموسًا، ووصل: " + type(entry).__name__)
    if "name" not in entry or "age_minutes" not in entry:
        raise CleanupError("المدخل يحتاج مفتاحي name وage_minutes")
    entry_name = entry["name"]
    if not isinstance(entry_name, str) or not entry_name:
        raise CleanupError("اسم المدخل يجب أن يكون نصًا غير فارغ")
    _require_age(entry["age_minutes"], "عمر المدخل")


def is_temp_name(name: str) -> bool:
    """يفحص أن الاسم يطابق أحد النمطين المؤقتين.

    العقد: البادئة "tmp_" أو اللاحقة ".tmp" تكفيان كلًّا على حدة.
    """
    if not isinstance(name, str):
        raise CleanupError("الاسم يجب أن يكون نصًا")
    return name.startswith(TEMP_PREFIX) or name.endswith(TEMP_SUFFIX)


def decide_entry(entry: Dict[str, object], min_age_minutes: int = 60) -> Dict[str, object]:
    """يقرر مصير ملف مؤقت واحد.

    أمثلة:
    - "tmp_report" عمر 120 بحد 60: حذف بسبب stale_temp.
    - "notes.txt" أي كان عمرها: إبقاء بسبب not_temp.

    العقد: delete=True فقط لنمط مؤقت عمره ≥ الحد؛ والحد يجب أن يكون
    عددًا صحيحًا ≥ 0.
    """
    _require_entry(entry)
    _require_age(min_age_minutes, "الحد الأدنى للعمر")
    name = str(entry["name"])
    age = int(entry["age_minutes"])  # type: ignore[arg-type]
    if not is_temp_name(name):
        return {"name": name, "delete": False, "reason": "not_temp"}
    if age >= min_age_minutes:
        return {"name": name, "delete": True, "reason": "stale_temp"}
    return {"name": name, "delete": False, "reason": "too_young"}


def decide_batch(entries: List[Dict[str, object]], min_age_minutes: int = 60) -> List[Dict[str, object]]:
    """يطبق القرار على دفعة مدخلات بالترتيب نفسه.

    العقد: طول النواتج يساوي طول المدخلات؛ وكل قرار يعود لمدخله بنفس
    الترتيب؛ وقائمة فارغة تعطي قائمة فارغة.
    """
    if not isinstance(entries, (list, tuple)):
        raise CleanupError("الدفعة يجب أن تكون قائمة أو صفًا")
    decisions: List[Dict[str, object]] = []
    for entry in entries:
        decisions.append(decide_entry(entry, min_age_minutes))
    return decisions
