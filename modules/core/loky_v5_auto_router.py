"""Conservative intent gate for automatic LOKY tool-agent routing."""
from __future__ import annotations
import re

# These are explicit task/action phrases, not ordinary conversational questions.
_ACTION = re.compile(
    r'(?:عدّل|عدل|تعدل|تعدّل|اصلح|أصلح|تصلح|صلّح|صلح|نفّذ|نفذ|تنفذ|اختبر|تختبر|شغّل الاختبارات|شغل الاختبارات|'
    r'راجع الكود|حلّل المشروع|حلل المشروع|افهم المشروع|اكتب كود|اكتب برنامج|'
    r'أنشئ ملف|انشئ ملف|اعمل ملف|تعمل ملف|حوّل الملف|حول الملف|نظّم الملفات|نظم الملفات|تنظم الملفات|'
    r'استخرج البيانات|تستخرج البيانات|حلّل البيانات|حلل البيانات|تحلل البيانات|اعمل بحث|تعمل بحث|ابحث عن معلومات|ابحثي في الملفات|ابحث في ملفاتي|ابحثي في ملفاتي|ادخل المنصة|ادخلي المنصة|افتح المنصة|افتحي المنصة|راجع الكورس|راجعي الكورس|شوف المحاضرات|شوفي المحاضرات|احسب المحاضرات|احسبي المحاضرات|جمع المحاضرات|اجمع المحاضرات|'
    r'قارن المصادر|تقارن المصادر|تحقق من المصادر|تتحقق من المصادر|لخّص الملف|لخص الملف|تلخص الملف|لخّص المحاضرة|لخص المحاضرة|تلخص المحاضرة|'
    r'اعمل عرض|تعمل عرض|صمّم صورة|صمم صورة|تصمم صورة|أنشئ صورة|انشئ صورة|جهّز تقرير|جهز تقرير|تجهز تقرير|'
    r'build|fix|debug|refactor|edit|modify|write code|create (?:a )?(?:file|script|app)|'
    r'run tests|test the project|analyze (?:the )?project|summari[sz]e (?:this )?file)', re.I)


def should_route_to_agent(message: str, has_attachments: bool = False) -> bool:
    text = str(message or '').strip()
    if not text:
        return False
    if has_attachments and _ACTION.search(text):
        return True
    return bool(_ACTION.search(text))
