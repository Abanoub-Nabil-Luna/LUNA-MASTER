# -*- coding: utf-8 -*-
"""سياسة إعادة المحاولة الموحدة لأكواد أخطاء مزودات النماذج (النظام 26).

هذه الوحدة هي المصدر الوحيد المعلن لقرارات الـfailover في موجّه النماذج:
- تصنيف رسالة الخطأ إلى كود معلوم (401/403/404/429/500/502/503/timeout/شبكة/...).
- جدول قرار لكل كود: تخطي المزود، أو الانتقال للمرشح التالي، أو إعادة على نفس النموذج.
- ضبط اختياري بالبيئة (LOKY_RETRY_DELAY_503/500 وLOKY_RETRY_COUNT_503/500)
  مع تجاهل صامت لأي قيمة غير صالحة بدل الانهيار.
- تقرير عربي مقروء describe_policy() لعرض السياسة الحالية في التشخيص.

السلوك الافتراضي مطابق للسلوك المثبت في موجّه النماذج قبل هذه الوحدة
(401/403 تخطي، 429/500 انتقال فوري، 503 إعادة واحدة بعد 1.5ث، 404 تعليم النموذج
ميتًا) حتى لا ينكسر أي اختبار قائم — والجديد هو إعلان القرار وتوثيقه في
المحاولات والنتيجة والملخص. بلا أسرار: لا شيء هنا يقرأ مفاتيح API أو يطبعها.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass

# ---------------------------------------------------------------- الأكواد ---
CODE_UNAUTHORIZED = "401"                   # مفتاح مرفوض أو غير مصرح
CODE_FORBIDDEN = "403"                      # المفتاح صحيح لكن الوصول ممنوع
CODE_NOT_FOUND = "404"                      # النموذج لم يعد متاحًا لدى المزود
CODE_RATE_LIMITED = "429"                   # تجاوز حد الطلبات
CODE_SERVER_ERROR = "500"                   # خطأ داخلي بالمزود
CODE_BAD_GATEWAY = "502"                    # بوابة سيئة
CODE_SERVICE_UNAVAILABLE = "503"            # ازدحام/خدمة غير متاحة مؤقتًا
CODE_TIMEOUT = "timeout"                    # المهلة انتهت دون رد كامل
CODE_NETWORK = "network"                    # فشل اتصال شبكي (DNS/إعادة ضبط/...)
CODE_EMPTY_RESPONSE = "empty_response"      # استجابة فارغة بلا نص
CODE_INVALID_RESPONSE = "invalid_response"  # استجابة بصيغة غير متوقعة
CODE_UNKNOWN = "other"                      # أي خطأ آخر غير مصنف

# ------------------------------------------------------------ القرارات ---
ACTION_RETRY_SAME_MODEL = "retry_same_model"   # إعادة على نفس الموديل بعد مهلة قصيرة
ACTION_NEXT_CANDIDATE = "next_candidate"       # الانتقال للمرشح التالي في الخطة
ACTION_SKIP_PROVIDER = "skip_provider"         # تخطي بقية موديلات هذا المزود

_ACTION_LABELS = {
    ACTION_RETRY_SAME_MODEL: "إعادة على نفس النموذج",
    ACTION_NEXT_CANDIDATE: "الانتقال للمرشح التالي",
    ACTION_SKIP_PROVIDER: "تخطي المزود",
}

# ترتيب العرض الثابت في التقارير والملخصات.
REPORTED_CODE_ORDER = (
    CODE_UNAUTHORIZED,
    CODE_FORBIDDEN,
    CODE_NOT_FOUND,
    CODE_RATE_LIMITED,
    CODE_SERVER_ERROR,
    CODE_BAD_GATEWAY,
    CODE_SERVICE_UNAVAILABLE,
    CODE_TIMEOUT,
    CODE_NETWORK,
    CODE_EMPTY_RESPONSE,
    CODE_INVALID_RESPONSE,
    CODE_UNKNOWN,
)

_HTTP_CODE_RE = re.compile(r"HTTP\s*(\d{3})", re.IGNORECASE)

# علامات التصنيف (تُقارن مع الرسالة بعد تحويلها لحروف صغيرة) — الترتيب مقصود.
_TIMEOUT_MARKERS = ("timeout", "timed out", "انتهت المهلة")
_NETWORK_MARKERS = ("تعذر الاتصال", "urlerror", "connectionreseterror",
                    "connection error", "connection refused", "getaddrinfo failed",
                    "name or service not known", "network")
_NOT_FOUND_MARKERS = ("no longer available", "not_found", "model not found",
                      "does not exist")
_OVERLOAD_MARKERS = ("high demand", "unavailable", "overloaded")
_EMPTY_MARKERS = ("استجابة فارغة", "دون نص", "empty response")
_INVALID_MARKERS = ("ليست json", "غير متوقعة", "invalid response", "not valid json")


def classify_provider_error(message: str) -> str:
    """تصنيف رسالة خطأ مزود إلى كود من الأكواد المعلنة أعلاه.

    الترتيب مقصود: كود HTTP الصريح أولًا (401 يظل 401 حتى لو ذكرت الرسالة كلمات
    ازدحام)، ثم علامات النموذج غير المتاح، ثم المهلة قبل الشبكة («تعذر الاتصال:
    timeout» تُصنّف مهلة)، ثم الازدحام فالشبكة، فالاستجابة الفارغة/غير الصالحة،
    وأخيرًا «other». أي كود HTTP غير معروف يُعاد كما هو (مثل «529») ليقرره الجدول.
    """
    text = str(message or "")
    match = _HTTP_CODE_RE.search(text)
    if match:
        return match.group(1)
    lowered = text.lower()
    for marker in _NOT_FOUND_MARKERS:
        if marker in lowered:
            return CODE_NOT_FOUND
    for marker in _TIMEOUT_MARKERS:
        if marker in lowered:
            return CODE_TIMEOUT
    for marker in _OVERLOAD_MARKERS:
        if marker in lowered:
            return CODE_SERVICE_UNAVAILABLE
    for marker in _NETWORK_MARKERS:
        if marker in lowered:
            return CODE_NETWORK
    for marker in _EMPTY_MARKERS:
        if marker in lowered:
            return CODE_EMPTY_RESPONSE
    for marker in _INVALID_MARKERS:
        if marker in lowered:
            return CODE_INVALID_RESPONSE
    return CODE_UNKNOWN


@dataclass(frozen=True)
class RetryAction:
    """قرار معلن لمعالجة كود خطأ: ماذا نفعل، وكم ننتظر، وكم مرة، وهل نعلّم النموذج ميتًا."""

    action: str                     # أحد ACTION_* أعلاه
    delay_seconds: float = 0.0      # مهلة الانتظار قبل تنفيذ القرار (ثوانٍ)
    max_retries: int = 0            # أقصى عدد إعادات على نفس المرشح لهذا الكود
    mark_dead: bool = False         # هل يُعلَّم (المزود، النموذج) ميتًا لبقية الجلسة
    note: str = ""                  # شرح عربي قصير يظهر في التقارير


class ProviderRetryPolicy:
    """جدول قرار إعادة المحاولة لكل كود مزود — قابل للضبط بالبيئة وعرضه كتقرير."""

    def __init__(self, delay_overload: float = 1.5, retry_overload: int = 1,
                 delay_server_error: float = 0.0, retry_server_error: int = 0):
        self.delay_overload = max(0.0, float(delay_overload))
        self.retry_overload = max(0, int(retry_overload))
        self.delay_server_error = max(0.0, float(delay_server_error))
        self.retry_server_error = max(0, int(retry_server_error))

    # -------------------------------------------------------------- الجدول ---
    def action_for(self, code: str) -> RetryAction:
        """القرار المعلن لكود معين — بلا شروط متفرقة داخل كود الموجّه."""
        code = str(code or CODE_UNKNOWN)
        if code == CODE_UNAUTHORIZED:
            return RetryAction(ACTION_SKIP_PROVIDER, 0.0, 0, False,
                               "مفتاح مرفوض: بقية موديلات المزود لن تتحسن بموديل آخر")
        if code == CODE_FORBIDDEN:
            return RetryAction(ACTION_SKIP_PROVIDER, 0.0, 0, False,
                               "الوصول ممنوع لهذا المفتاح: الانتقال لمزود آخر مباشرة")
        if code == CODE_NOT_FOUND:
            return RetryAction(ACTION_NEXT_CANDIDATE, 0.0, 0, True,
                               "النموذج لم يعد متاحًا: تعليمه ميتًا والانتقال للمرشح التالي")
        if code == CODE_SERVICE_UNAVAILABLE:
            return RetryAction(ACTION_RETRY_SAME_MODEL, self.delay_overload,
                               self.retry_overload, False,
                               "ازدحام لحظي: إعادة قصيرة على نفس النموذج قبل البديل")
        if code == CODE_SERVER_ERROR:
            if self.retry_server_error > 0:
                return RetryAction(ACTION_RETRY_SAME_MODEL, self.delay_server_error,
                                   self.retry_server_error, False,
                                   "خطأ داخلي بالمزود: إعادة مضبوطة بالبيئة قبل البديل")
            return RetryAction(ACTION_NEXT_CANDIDATE, 0.0, 0, False,
                               "خطأ داخلي بالمزود: انتقال فوري للمرشح التالي")
        return RetryAction(ACTION_NEXT_CANDIDATE, 0.0, 0, False,
                           "خطأ مؤقت أو غير مصنف: انتقال فوري للمرشح التالي")

    # ------------------------------------------------------------- البيئة ---
    @classmethod
    def from_env(cls, env: "dict[str, str] | None" = None) -> "ProviderRetryPolicy":
        """بناء السياسة من متغيرات البيئة مع تجاهل صامت لأي قيمة غير صالحة.

        LOKY_RETRY_DELAY_503 وLOKY_RETRY_COUNT_503 لازدحام 503،
        وLOKY_RETRY_DELAY_500 وLOKY_RETRY_COUNT_500 لخطأ 500 الداخلي.
        """
        source = os.environ if env is None else env

        def _num(name: str, default: float) -> float:
            raw = str(source.get(name, "") or "").strip()
            if not raw:
                return default
            try:
                value = float(raw)
            except (TypeError, ValueError):
                return default
            return value if value >= 0.0 else default

        def _count(name: str, default: int) -> int:
            raw = str(source.get(name, "") or "").strip()
            if not raw:
                return default
            try:
                value = int(float(raw))
            except (TypeError, ValueError):
                return default
            return value if value >= 0 else default

        return cls(
            delay_overload=_num("LOKY_RETRY_DELAY_503", 1.5),
            retry_overload=_count("LOKY_RETRY_COUNT_503", 1),
            delay_server_error=_num("LOKY_RETRY_DELAY_500", 0.0),
            retry_server_error=_count("LOKY_RETRY_COUNT_500", 0),
        )

    # ------------------------------------------------------------ التقارير ---
    def code_summary(self) -> dict[str, dict[str, object]]:
        """ملخص آمن للطباعة: قرار لكل كود معلوم بلا أي مفاتيح أو مسارات."""
        summary: dict[str, dict[str, object]] = {}
        for code in REPORTED_CODE_ORDER:
            action = self.action_for(code)
            summary[code] = {
                "action": action.action,
                "action_label": _ACTION_LABELS.get(action.action, action.action),
                "note": action.note,
                "delay_seconds": action.delay_seconds,
                "max_retries": action.max_retries,
                "mark_dead": action.mark_dead,
            }
        return summary

    def describe(self) -> str:
        """تقرير عربي متعدد الأسطر بالسياسة الحالية — جاهز للوحة التشخيص."""
        lines = ["سياسة إعادة المحاولة لأكواد أخطاء المزودات:"]
        for code in REPORTED_CODE_ORDER:
            action = self.action_for(code)
            dead_note = "، تعليم النموذج ميتًا" if action.mark_dead else ""
            lines.append(
                f"- {code}: {_ACTION_LABELS.get(action.action, action.action)}"
                f" (تأخير {action.delay_seconds:g}ث، إعادات {action.max_retries}{dead_note})"
                f" — {action.note}"
            )
        return "\n".join(lines)


def describe_policy(policy: "ProviderRetryPolicy | None" = None) -> str:
    """غلاف دالة حرة لتقرير السياسة (تُمرَّر سياسة أو تُبنى الافتراضية)."""
    return (policy if policy is not None else ProviderRetryPolicy()).describe()


__all__ = [
    "CODE_UNAUTHORIZED", "CODE_FORBIDDEN", "CODE_NOT_FOUND", "CODE_RATE_LIMITED",
    "CODE_SERVER_ERROR", "CODE_BAD_GATEWAY", "CODE_SERVICE_UNAVAILABLE",
    "CODE_TIMEOUT", "CODE_NETWORK", "CODE_EMPTY_RESPONSE", "CODE_INVALID_RESPONSE",
    "CODE_UNKNOWN", "ACTION_RETRY_SAME_MODEL", "ACTION_NEXT_CANDIDATE",
    "ACTION_SKIP_PROVIDER", "REPORTED_CODE_ORDER", "RetryAction",
    "ProviderRetryPolicy", "classify_provider_error", "describe_policy",
]
