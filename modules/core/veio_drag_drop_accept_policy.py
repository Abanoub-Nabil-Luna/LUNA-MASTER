# -*- coding: utf-8 -*-
"""وحدة VEIO — سياسة قبول السحب والإفلات (veio_drag_drop_accept_policy).

تقرر قبول دفعة ملفات مسقطة في التطبيق أو رفضها وفق حدود صريحة:
عدد الملفات، الامتدادات المسموحة، حجم الملف الواحد، والحجم الكلي —
قراءة خالصة للأسماء والأحجام الممررة بلا نظام ملفات.

العقد:
- كل ملف قاموس فيه name (نص غير فارغ) وsize_bytes (عدد صحيح ≥ 0).
- أسباب الرفض ثابتة وبترتيب فحص ثابت: count ثم extension ثم
  each_size ثم total_size؛ والقبول يعني قائمة أسباب فارغة.
- الامتداد يبدأ بنقطة ويُقرأ من آخر نقطة في الاسم؛ واسم بلا نقطة
  امتداده فارغ فلا يطابق قائمة مسموحة.
- أي مدخل غير صحيح يرفع DropPolicyError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict, List

__all__ = ["DropPolicyError", "DEFAULT_ALLOWED_EXTENSIONS", "decide_drop", "first_reject_reason"]


class DropPolicyError(ValueError):
    """خطأ سياسة السحب والإفلات — الرسائل عربية للمستخدم."""


DEFAULT_ALLOWED_EXTENSIONS = frozenset([".png", ".jpg", ".jpeg", ".pdf"])


def _require_file(entry) -> None:
    """يفرض شكل الملف: قاموس باسم نصي وحجم صحيح غير سالب."""
    if not isinstance(entry, dict):
        raise DropPolicyError("الملف يجب أن يكون قاموسًا، ووصل: " + type(entry).__name__)
    if "name" not in entry or "size_bytes" not in entry:
        raise DropPolicyError("الملف يحتاج مفتاحي name وsize_bytes")
    if not isinstance(entry["name"], str) or not entry["name"]:
        raise DropPolicyError("اسم الملف يجب أن يكون نصًا غير فارغ")
    size = entry["size_bytes"]
    if not isinstance(size, int) or isinstance(size, bool):
        raise DropPolicyError("حجم الملف يجب أن يكون عددًا صحيحًا")
    if size < 0:
        raise DropPolicyError("حجم الملف لا يمكن أن يكون سالبًا")


def _require_limit(value, name: str) -> None:
    """يفرض حدًا صحيحًا موجبًا."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise DropPolicyError("الحد " + name + " يجب أن يكون عددًا صحيحًا")
    if value < 1:
        raise DropPolicyError("الحد " + name + " يجب أن يكون 1 على الأقل")


def file_extension(name: str) -> str:
    """يعيد امتداد الاسم بحروف صغيرة أو نصًا فارغًا بلا نقطة.

    العقد: الملفات المخفية بلا امتداد تعامل كبقية الأسماء بلا نقطة.
    """
    if not isinstance(name, str):
        raise DropPolicyError("الاسم يجب أن يكون نصًا")
    dot = name.rfind(".")
    if dot <= 0:
        return ""
    return name[dot:].lower()


def decide_drop(files: List[Dict[str, object]], max_count: int = 10,
                max_each_bytes: int = 52428800, max_total_bytes: int = 209715200,
                allowed_extensions=DEFAULT_ALLOWED_EXTENSIONS) -> Dict[str, object]:
    """يقرر قبول الدفعة كلها أو رفضها مع أسباب الرفض.

    أمثلة:
    - صورة واحدة صغيرة ضمن القائمة: قبول.
    - 11 ملفًا بحد 10: رفض بسبب count.

    العقد: الأسباب تُفحص وتُجمع بالترتيب الثابت في العقد؛ وقائمة
    فارغة تعطي قبولًا مباشرًا.
    """
    if not isinstance(files, (list, tuple)):
        raise DropPolicyError("قائمة الملفات يجب أن تكون قائمة أو صفًا")
    _require_limit(max_count, "الأقصى للعدد")
    _require_limit(max_each_bytes, "الأقصى للملف الواحد")
    _require_limit(max_total_bytes, "الأقصى الكلي")
    allowed = frozenset(allowed_extensions)
    for entry in files:
        _require_file(entry)
    reasons: List[str] = []
    if len(files) > max_count:
        reasons.append("count")
    for entry in files:
        name = str(entry["name"])  # type: ignore[arg-type]
        if file_extension(name) not in allowed:
            reasons.append("extension")
            break
    for entry in files:
        if int(entry["size_bytes"]) > max_each_bytes:  # type: ignore[arg-type]
            reasons.append("each_size")
            break
    total = sum(int(entry["size_bytes"]) for entry in files)  # type: ignore[arg-type]
    if total > max_total_bytes:
        reasons.append("total_size")
    return {"accept": len(reasons) == 0, "reasons": reasons, "total_bytes": total}


def first_reject_reason(files: List[Dict[str, object]]) -> str:
    """يعيد أول سبب رفض أو نصًا فارغًا عند القبول.

    العقد: النتيجة تساوي أول عنصر من reasons في decide_drop.
    """
    decision = decide_drop(files)
    reasons = decision["reasons"]
    if not reasons:
        return ""
    return str(reasons[0])
