"""Conservative intent gate for automatic LOKY tool-agent routing."""
from __future__ import annotations
import re

from loky_mode_router import normalize_text

# These are explicit task/action phrases, not ordinary conversational questions.
_ACTION = re.compile(
    r'(?:عدّل|عدل|تعدل|تعدّل|اصلح|أصلح|تصلح|صلّح|صلح|نفّذ|نفذ|تنفذ|اختبر|تختبر|شغّل الاختبارات|شغل الاختبارات|'
    r'راجع الكود|حلّل المشروع|حلل المشروع|افهم المشروع|اكتب كود|اكتب برنامج|'
    r'أنشئ ملف|انشئ ملف|اعمل ملف|تعمل ملف|حوّل الملف|حول الملف|نظّم الملفات|نظم الملفات|تنظم الملفات|'
    r'استخرج البيانات|تستخرج البيانات|حلّل البيانات|حلل البيانات|تحلل البيانات|اعمل بحث|تعمل بحث|ابحث عن معلومات|ابحثي في الملفات|ابحث في ملفاتي|ابحثي في ملفاتي|ادخل المنصة|ادخلي المنصة|ادخلي على المنصة|افتح المنصة|افتحي المنصة|افتحي موقع المذاكرة|راجع الكورس|راجعي الكورس|تابع الكورس|تابعي الكورس|استكمل فحص الكورس|استكملي فحص الكورس|اكمل فحص الكورس|كملي فحص الكورس|شوف المحاضرات|شوفي المحاضرات|شوفي عندي كام محاضرة|احسب المحاضرات|احسبي المحاضرات|احسبي مدة المحاضرات|مدة كل محاضرة|كل محاضرة مدتها|عدد المحاضرات|كام محاضرة|كم محاضرة|جمع المحاضرات|اجمع المحاضرات|اسأل من مصادر الدراسة|اسأليني من مصادري|ابحثي في المحاضرات|دوري في مصادر الدراسة|لخّصي المحاضرة|لخصي المحاضرة|لخصي الملف|راجعي الملف|افحصي الملف|'
    r'قارن المصادر|تقارن المصادر|تحقق من المصادر|تتحقق من المصادر|لخّص الملف|لخص الملف|تلخص الملف|لخّص المحاضرة|لخص المحاضرة|تلخص المحاضرة|اشرحلي من الملف|اشرح من مصادري|دورلي في المحاضرات|'
    r'اعمل عرض|تعمل عرض|صمّم صورة|صمم صورة|تصمم صورة|أنشئ صورة|انشئ صورة|جهّز تقرير|جهز تقرير|تجهز تقرير|'
    r'build|fix|debug|refactor|edit|modify|write code|create (?:a )?(?:file|script|app)|'
    r'run tests|test the project|analyze (?:the )?project|summari[sz]e (?:this )?file)', re.I)
_BROWSER_ACTION = re.compile(
    r"(?:افتح(?:ي)?\s+(?:(?:ال)?(?:موقع|مواقع|صفحه|صفحات|رابط|متصفح)|https?://|www\.)|"
    r"ادخل(?:ي)?\s+(?:(?:على|علي|الي|في)\s+)?(?:ال)?(?:موقع|صفحه|رابط)|"
    r"تصفح(?:ي)?\s+(?:(?:ال)?(?:موقع|المواقع|ويب|الويب|انترنت|الانترنت|صفحه|صفحات))|"
    r"(?:افحص|افحصي|اقرا|اقراي|اقرأ|اقرئي)\s+(?:ال)?(?:صفحه|موقع)|"
    r"open\s+(?:(?:the\s+)?(?:website|site|webpage|page|browser)|https?://|www\.)|"
    r"visit\s+(?:the\s+)?(?:website|site|webpage)|browse(?:\s+(?:the\s+)?(?:website|site|web|internet))?|"
    r"navigate\s+to|inspect\s+(?:the\s+)?page|use\s+(?:the\s+)?browser)"
)

def should_route_to_agent(message: str, has_attachments: bool = False) -> bool:
    text = str(message or '').strip()
    if not text:
        return False
    normalized = normalize_text(text)
    if has_attachments and (_ACTION.search(text) or _ACTION.search(normalized)):
        return True
    return bool(
        _ACTION.search(text) or _ACTION.search(normalized)
        or _BROWSER_ACTION.search(text) or _BROWSER_ACTION.search(normalized)
    )
