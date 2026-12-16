"""Runtime Arabic/English localization for VEIO's Qt desktop shell.

Translations are intentionally exact-match: user content, model IDs, provider
names, filenames and project data are never rewritten. New widgets are picked
up when Qt creates/shows them; dynamic labels are re-evaluated on show.
"""
from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QTimer, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QAbstractButton, QComboBox, QGroupBox, QLabel, QLineEdit, QMenu,
    QPlainTextEdit, QTabWidget, QTextEdit, QWidget,
)


_AR_TO_EN = {
    # Shell and navigation
    "الرئيسية": "Home",
    "المحادثة": "Chat",
    "المحادثة وسجلها": "Chat and history",
    "المشاريع": "Projects",
    "الوكلاء": "Agents",
    "الوكلاء وتنفيذ المهام": "Agents and tasks",
    "الذاكرة": "Memory",
    "الذاكرة وإدارتها": "Memory management",
    "الدراسة": "Study",
    "مركز الدراسة والتعلم": "Study center",
    "الصوت": "Voice",
    "الصوت والمحادثة الصوتية": "Voice and live conversation",
    "الملفات": "Files",
    "الملفات والمرفقات": "Files and attachments",
    "الإعدادات": "Settings",
    "المزيد": "More",
    "صفحات إضافية": "More pages",
    "VEIO — مساعدك الذكي": "VEIO — Your AI assistant",
    "إظهار / إخفاء سجل المحادثات": "Show / hide chat history",
    "اختيار نموذج الذكاء الاصطناعي": "Choose AI model",
    "محادثة جديدة": "New chat",
    "＋  محادثة جديدة": "＋  New chat",
    "＋ محادثة جديدة": "＋ New chat",
    "مشاركة المحادثة": "Share conversation",
    "مشاركة المحادثة — نسخ النص": "Share conversation — copy text",
    "الإضافات والتكاملات": "Extensions and integrations",
    "ابحث أو اسأل LUNA…  (Enter)": "Search or ask LUNA… (Enter)",
    "يبحث في محادثاتك الحقيقية — Enter ينقل إلى خانة بحث المحادثة": "Searches your conversations — Enter opens chat search",
    "لوحة الأوامر السريعة (Ctrl+K)": "Quick command palette (Ctrl+K)",
    "اقتراحات وتحسينات VEIO": "VEIO suggestions and improvements",
    "حساب: {_account_name} — الإعدادات": "Account: {_account_name} — Settings",
    "تبديل اتجاه الواجهة بين العربية والإنجليزية": "Switch the interface language between Arabic and English",
    "التبديل إلى الإنجليزية LTR": "Switch to English",
    "التبديل إلى العربية RTL": "Switch to Arabic",
    "القائمة الرئيسية والخيارات": "Main menu and options",
    "إدارة VEIO والإعدادات": "VEIO management and settings",
    "مركز التطوير الذاتي": "Self-improvement center",
    "إدارة ميزات VEIO وحالتها": "Manage VEIO features and status",
    "المهارات والميزات": "Skills and features",
    "أوامر الميزات": "Feature commands",
    "التكاملات (GitHub / MCP)": "Integrations (GitHub / MCP)",
    "مركز الإضافات / المتجر": "Extensions center / store",
    "إعدادات الصوت": "Audio settings",
    "إظهار LUNA العائمة فوق سطح المكتب": "Show floating LUNA on the desktop",

    "إدارة النماذج": "Manage models",
    "تغيير النموذج": "Change model",
    "المظهر": "Appearance",
    "لون التمييز": "Accent color",
    "التركيز": "Focus",
    "وضع الخصوصية": "Privacy mode",
    "عادي — استخدام الخدمات المتاحة": "Normal — use available services",
    "متوازن — تقليل حفظ التفاصيل": "Balanced — save fewer details",
    "خاص — منع الاتصالات السحابية": "Private — block cloud connections",
    "▶ تشغيل التعلم": "▶ Start learning",
    "⏸ إيقاف التعلم": "⏸ Stop learning",
    "⛔ إيقاف طوارئ": "⛔ Emergency stop",
    "إيقاف الإجراءات الخارجية والتعلم والصوت مؤقتًا": "Temporarily stop external actions, learning and audio",
    "إعدادات Focus Assist متاحة على Windows فقط.": "Focus Assist settings are available on Windows only.",
    "تصغير": "Minimize",
    "تكبير / استعادة": "Maximize / restore",
    "طي / توسيع القائمة الجانبية": "Collapse / expand sidebar",
    "طي / توسيع القائمة الجانبية  (Ctrl+B)": "Collapse / expand sidebar (Ctrl+B)",
    # Dashboard
    "الخطة": "Plan",
    "محلية بالكامل — بلا اشتراك": "Fully local — no subscription",

    "API CONFIGURED": "API CONFIGURED",
    "SETUP NEEDED": "SETUP NEEDED",
    "مفتاح مزوّد الذكاء مضبوط؛ الاتصال الفعلي يحتاج إنترنت.": "AI provider key is configured; a real connection still needs internet access.",
    "اضبط مفتاح مزوّد الذكاء في ملف .env لبدء المحادثة.": "Set your AI provider key in the .env file to start chatting.",
    "القائمة والإعدادات": "Menu and settings",
    "مزوّد ونموذج المحادثة الحاليان": "Current chat provider and model",
    "صباح الخير": "Good morning",
    "نهارك سعيد": "Good day",
    "مساء الخير": "Good evening",
    "مساحة عملك الذكية جاهزة.": "Your intelligent workspace is ready.",
    "LISTEN FOR  “LUNA”  ·  جاهزة للاستماع": "LISTEN FOR “LUNA” · Ready",
    "جاهزة للاستماع": "Ready to listen",
    "بدء الاستماع لكلمة «LUNA»": "Start listening for “LUNA”",
    "وضع التصفح المتخفي": "Incognito mode",
    "أوقف إرسال المحادثات والمرفقات إلى خدمات الذكاء الاصطناعي السحابية.": "Stop sending conversations and attachments to cloud AI services.",
    "تشغيل الوضع الخاص": "Enable private mode",
    "سياق النافذة النشطة": "Active window context",
    "يسمح بإضافة اسم النافذة النشطة إلى طلبك عند الاستعانة بـ LUNA؛ لا توجد مراقبة مستمرة للشاشة.": "Allows the active window title to be included when you ask LUNA for help; the screen is not continuously monitored.",
    "السماح بسياق النافذة": "Allow active-window context",
    "اقتراحات VEIO": "VEIO suggestions",
    "راجع اقتراحات تحسين VEIO، واختر بنفسك ما تريد تطبيقه.": "Review VEIO improvement suggestions and choose what to apply.",
    "فتح الاقتراحات  ←": "Open suggestions  ←",
    "ابدأ محادثة": "Start a conversation",
    "افتح محادثة جديدة مع LUNA فورًا.": "Open a new conversation with LUNA.",
    "استكشف الوكلاء": "Explore agents",
    "مركز الوكيل وتنفيذ المهام.": "Agent center and task execution.",
    "اسأل LUNA عن دراستك": "Ask LUNA about your studies",
    "ابحثي في مصادرك أو تابعي كورساتك من المحادثة.": "Search your sources or follow your courses from chat.",
    "ابحثي في ملفاتي": "Search my files",
    "اطلبي من LUNA البحث داخل أسماء الملفات ومحتواها.": "Ask LUNA to search filenames and file contents.",
    "VEIO  ·  YOUR PERSONAL AI DESKTOP  ·  الخصوصية تحت تحكمك": "VEIO · YOUR PERSONAL AI DESKTOP · PRIVACY UNDER YOUR CONTROL",
    "إرفاق الملفات": "Attach files",
    "اسأل LUNA أي شيء…": "Ask LUNA anything…",
    "الإدخال الصوتي": "Voice input",
    "إرسال": "Send",
    "نظرة سريعة": "Quick overview",
    "النموذج النشط": "Active model",
    "حالة النظام": "System status",
    "بريفينج الصباح": "Morning briefing",
    "ملخص مصادرك المحلية — بدون موديل": "Summary of your local sources — no model required",

    # Chat and composer
    "المحادثات": "Conversations",
    "🔍  بحث في المحادثات": "🔍  Search conversations",
    "المحادثات محفوظة على جهازك": "Your conversations are saved on this device",
    "بحث في المحادثات": "Search conversations",
    "محادثة بدون عنوان": "Untitled conversation",
    "محادثة عامة": "General conversation",
    "أنا LUNA، أقدر أساعدك في إيه؟": "I'm LUNA. How can I help?",
    "↓ أحدث رسالة": "↓ Latest message",
    "الانتقال إلى أحدث رسالة في المحادثة": "Jump to the latest message",
    "يفكّر...": "Thinking...",
    "معاينة الرد الجاري — غير نهائية": "Live response preview — not final",
    "لا توجد ملفات مرفقة": "No files attached",
    "اكتب لـ LUNA أو الصق صورة...  (Enter إرسال • Shift+Enter سطر جديد • ↑ رسالتك السابقة)": "Message LUNA or paste an image… (Enter to send · Shift+Enter for a new line · ↑ previous message)",
    "اختيار أداة دراسة ومذاكرة": "Choose a study tool",
    "التحدث إلى LUNA": "Talk to LUNA",
    "تشغيل أو إيقاف الاستماع المستمر": "Start or stop continuous listening",
    "إضافة ملفات وصور وأدوات ورسالة بحث": "Add files, images, tools or a search request",
    "إضافة": "Add",
    "المزود الحالي: {current_label} — اضغط للتغيير": "Current provider: {current_label} — click to change",

    "استخدام الذاكرة": "Use memory",
    "إرفاق صور": "Attach images",
    "رفع صور": "Upload images",
    "توليد صورة": "Generate image",
    "أدوات أخرى": "More tools",
    "أدوات الدراسة": "Study tools",
    "محادثة صوتية مباشرة": "Live voice conversation",
    "فريق الوكلاء": "Agent team",
    "تنسيق متعدد الوكلاء لهذه الرسالة فقط": "Use multiple agents for this message only",
    "إيقاف/تشغيل الاسترجاع لهذه الرسالة فقط؛ لا يحذف الذكريات": "Toggle memory retrieval for this message only; this does not delete memories",
    "بحث على الويب": "Web search",
    "بحث حقيقي مع المصادر لهذه الرسالة": "Real web search with sources for this message",
    "خيار": "Option",
    "جاهزة": "Ready",
    "تفكّر…": "Thinking…",
    "تبحث…": "Searching…",
    "تقرأ…": "Reading…",
    "تخطّط…": "Planning…",
    "تنفّذ…": "Executing…",
    "بانتظار تأكيدك": "Waiting for your confirmation",
    "اكتملت": "Completed",
    "فشلت": "Failed",
    "نسخ": "Copy",
    "استماع": "Listen",
    "إعادة التوليد": "Regenerate",
    "أنت": "You",
    "أنت (صوت)": "You (voice)",
    "ملف": "File",
    # Projects page and editor
    "اسم المشروع": "Project name",
    "وصف قصير (اختياري)": "Short description (optional)",
    "وسوم مفصولة بفاصلة": "Tags separated by commas",
    "الاسم": "Name",
    "الوصف": "Description",
    "الوسوم": "Tags",
    "إنشاء": "Create",
    "إلغاء": "Cancel",
    "فتح المشروع": "Open project",
    "لا يوجد وصف": "No description",
    "ابحث بالاسم أو الوصف أو الوسم…": "Search by name, description or tag…",
    "  مشروع جديد": "  New project",
    "مشروع جديد": "New project",
    "  المشاريع": "  Projects",
    "حذف المشروع": "Delete project",
    "حفظ التعديلات": "Save changes",
    "الأساسيات": "Basics",
    "وصف المشروع": "Project description",
    "تعليمات المشروع": "Project instructions",
    "تُحفظ كنص مرجعي لهذا المشروع، ولا تُنفَّذ تلقائيًا.": "Saved as reference text for this project; it is not executed automatically.",

    "إضافة ملفات": "Add files",
    "إزالة المحدد": "Remove selected",
    "الروابط": "Links",
    "إضافة رابط": "Add link",
    "مساحات المشاريع غير متاحة حاليًا؛ تعذّر تهيئة التخزين المحلي.": "Project workspaces are currently unavailable; local storage could not be initialized.",
    "لا توجد مشاريع بعد. أنشئ مشروعًا لتجمع تعليماتك وملفاتك وروابطك في مكان واحد.": "No projects yet. Create one to keep instructions, files and links together.",
    "لا توجد نتائج مطابقة للبحث أو الفلتر الحالي.": "No projects match the current search or filter.",
    "تم إنشاء المشروع": "Project created",
    "تم حفظ المشروع": "Project saved",
    "تمت إضافة الرابط": "Link added",
    "تم حذف المشروع": "Project deleted",
    "تم تحديث مرفقات المشروع": "Project attachments updated",
    "اختر ملفات للمشروع": "Choose files for the project",
    "حفظ المشروع": "Save project",
    "إزالة ملف": "Remove file",
    "تمت إزالة الملف": "File removed",



    # Apps and integrations center
    "التطبيقات والاتصالات": "Apps and connections",
    "تحديث الحالة": "Refresh status",
    "التطبيقات": "Apps",
    "نماذج الذكاء": "AI models",
    "Skills وPlugins": "Skills and plugins",
    "اربط التطبيقات بحسابك من هنا. زر + يفتح صفحة الاتصال أو تسجيل الدخول؛ ": "Connect your accounts here. The + button opens the connection or sign-in page; ",
    "لن يتم إرسال بياناتك أو الاتصال بخادم لمجرد فتح هذه الصفحة.": "Your data will not be sent and no server will be contacted just by opening this page.",
    "ابحث عن تطبيق: Google، Linear، Slack...": "Find an app: Google, Linear, Slack...",
    "كل التطبيقات": "All apps",
    "العمل والمشروعات": "Work and projects",
    "البريد والتواصل": "Email and communication",
    "الملفات والمستندات": "Files and documents",
    "الإنتاجية": "Productivity",
    "التطوير": "Development",
    "التصميم": "Design",
    "الأتمتة": "Automation",
    "اختر مزودًا للنماذج مثل GPT-6.3 Astra أو Claude. مفاتيح API تُحفظ في مخزن Windows المشفّر، ": "Choose a model provider such as GPT-6.3 Astra or Claude. API keys are stored in Windows encrypted storage, ",
    "ولا تظهر بعد حفظها.": "and are not displayed again after saving.",
    "تستعمل VEIO سجل المهارات ومتجر Claude Plugins الموجودين بالفعل. المهارات تعليمات غير موثوقة؛ لا تمنحها صلاحيات ولا تشغّل scripts تلقائيًا.": "VEIO uses its existing skills registry and Claude Plugins store. Skills are untrusted instructions; they receive no permissions and scripts are not run automatically.",
    "إضافة التطبيق أو إدارة اتصاله": "Add the app or manage its connection",
    # Settings
    "عام": "General",
    "إدارة VEIO": "VEIO management",
    "Windows": "Windows",


    "التحسين الذاتي": "Self-improvement",
    "الميزات": "Features",
    "التطبيقات وSkills": "Apps and skills",
    "التكاملات وMCP": "Integrations and MCP",
    "غرفة التحكم وLUNA": "Control room and LUNA",
    "تفضيلات": "Preferences",
    "المزود": "Provider",
    "النموذج": "Model",
    "الخصوصية": "Privacy",
    "عادي": "Normal",
    "متوازن": "Balanced",
    "خاص": "Private",
    "الرد بالصوت": "Voice replies",
    "كلمة التنشيط «LUNA»": "Wake word “LUNA”",
    "الاستماع المستمر": "Continuous listening",
    "صوت LUNA — VoiceTuT المصري": "LUNA voice — Egyptian VoiceTuT",
    "سرعة الكلام": "Speech rate",
    "مستوى صوت LUNA": "LUNA volume",
    "▶ تجربة صوت LUNA": "▶ Preview LUNA voice",
    "إيقاف الرد الصوتي الحالي": "Stop current voice reply",
    "إيقاف الاستماع المستمر": "Stop continuous listening",
    "أداء الأفاتار": "Avatar performance",
    "وضع الأداء": "Performance mode",
    "تلقائي حسب الجهاز": "Automatic for this device",
    "اقتصادي": "Power saving",

    "أعلى جودة": "Highest quality",
    "شخصية LUNA": "LUNA personality",
    "إرجاع الشخصية للوضع الافتراضي": "Restore default personality",
    "غرفة التحكم الهولوجرافية": "Holographic control room",
    "فتح غرفة التحكم الهولوجرافية": "Open holographic control room",
    "الأمان والصلاحيات": "Security and permissions",
    "إدارة المهارات والصلاحيات": "Manage skills and permissions",
    "تفعيل / إلغاء إيقاف الطوارئ": "Enable / disable emergency stop",
    "الذاكرة المستمرة": "Persistent memory",
    "السماح بحفظ واسترجاع سياق المحادثات تلقائيًا": "Allow conversation context to be saved and retrieved automatically",
    "القائمة الجانبية الزجاجية": "Glass sidebar",
    "توسيع الشريط تلقائيًا عند مرور المؤشر": "Expand the sidebar automatically on hover",
    "بدء التشغيل والشريط مطوي": "Start with the sidebar collapsed",
    "شفافية الشريط": "Sidebar opacity",
    "قوة التمويه عند الطفو": "Floating blur strength",
    "إعداد الاتصال مضبوط": "Connection is configured",
    "فحص حساب DeepSeek": "Check DeepSeek account",
    "فحص الحساب اختياري؛ يتطلب DEEPSEEK_API_KEY في ملف .env.": "Account check is optional; DEEPSEEK_API_KEY must be set in the .env file.",
    "تحتاج": "Requires",
    # Settings and common workspaces
    "الوضع": "Theme mode",
    "حجم الخط": "Font size",
    "صغير": "Small",
    "كبير": "Large",
    "أكبر": "Larger",
    "استعادة التصميم السابق": "Restore previous design",
    "يرجع إلى الثيم واللون اللذين كانا مستخدمين قبل تفعيل Violet Glass.": "Restore the theme and accent used before Violet Glass was enabled.",
    "مزود الذكاء الاصطناعي": "AI provider",
    "اختر المزوّد؛ تُحفظ المفاتيح محليًا في .env ولا تُعرض داخل الواجهة.": "Choose a provider; keys are stored locally in .env and are not displayed in the interface.",

    "الموديل": "Model",
    "مستوى الخصوصية": "Privacy level",
    "الوضع الخاص يوقف إرسال المحادثات والمرفقات إلى الخدمات السحابية، ويوقف الاستماع والرد الصوتي والتعلم السحابي.": "Private mode stops sending conversations and attachments to cloud services, and disables listening, voice replies and cloud learning.",
    "أبطأ بكثير · -20%": "Much slower · -20%",
    "أبطأ · -10%": "Slower · -10%",
    "هادئ · -5%": "Calm · -5%",
    "طبيعي · 0%": "Normal · 0%",
    "أسرع · +10%": "Faster · +10%",
    "أسرع بكثير · +20%": "Much faster · +20%",
    "اختيار صوت LUNA — VoiceTuT المصري": "Choose LUNA voice — Egyptian VoiceTuT",
    "تحسين مزامنة حروف العربية مع حركة الفم": "Improve Arabic phoneme and lip synchronization",
    "مظهر": "Appearance",
    "الأشياء الافتراضية": "Virtual props",
    "السماح لـ LUNA بإمساك الهاتف والتابلت والكوب والقلم ومؤشر الليزر وكارت العرض": "Allow LUNA to hold the phone, tablet, cup, pen, laser pointer and presentation card",
    "الزجاج المستقل للشريط الجانبي": "Independent sidebar glass",
    "تمويه خلفية Windows للشريط فقط؛ النص والأيقونات تظل حادة. شريط التمرير يضبط كثافة الطبقة الزجاجية، وليس نصف قطر التمويه.": "Windows backdrop blur applies only to the sidebar; text and icons remain sharp. The slider controls glass tint density, not blur radius.",
    "تفعيل تمويه الخلفية المستقل للشريط": "Enable independent sidebar backdrop blur",
    "كثافة الطبقة": "Tint density",
    "التمويه المستقل متاح على Windows فقط؛ سيبقى الشريط على تأثير الثيم العادي هنا.": "Independent backdrop blur is available on Windows only; the regular theme effect remains active here.",
    "الحالة": "Status",
    "الكل": "All",
    "نشط": "Active",
    "متوقف مؤقتًا": "Paused",
    "مؤرشف": "Archived",
    "اليوم": "Today",
    "أمس": "Yesterday",

    "رابط": "Link",
    "محفوظة": "Saved",
    "المرفقات الحالية": "Current attachments",
    "المرفقات لا تُحلل إلا بعد إرسال طلب من المستخدم.": "Attachments are analyzed only after the user sends a request.",
    "بحث في المرفقات الحالية...": "Search current attachments...",
    "＋ إضافة ملفات": "＋ Add files",

    "تحليل المرفقات في الشات": "Analyze attachments in chat",
    "أرشفة المحدد": "Archive selected",
    "فتح الأرشيف الذكي": "Open smart archive",
    "حدد مرفقًا أولًا لأرشفته.": "Select an attachment to archive first.",
    "أضف ملفًا واحدًا على الأقل.": "Add at least one file.",
    "تحليل الملفات المرفقة، ولخص محتواها وأجب عن أهم الأسئلة المتعلقة بها.": "Analyze the attached files, summarize their contents and answer the most important questions about them.",
    "إعدادات": "Settings",

    "الوضع ولون التمييز يُحفظان تلقائياً.": "Theme and accent are saved automatically.",



    "فحص مفتاح DeepSeek محليًا، والنماذج المتاحة، وحالة الرصيد. لا يعرض المفتاح.": "Checks the local DeepSeek key, available models and account balance. The key is never shown.",
    "قائمة المحادثات": "Conversation list",
    "صفحة الترحيب والاقتراحات عند عدم وجود رسائل، وإلا تظهر المحادثة.": "Welcome page and suggestions when there are no messages; otherwise the conversation is shown.",


    # Shared dialogs and status messages
    "تأكيد": "Confirm",
    "موافق": "OK",
    "حفظ": "Save",
    "تحديث": "Refresh",
    "حذف": "Delete",
    "إغلاق": "Close",
    "إعادة المحاولة": "Retry",
    "غير متصل": "Not connected",
    "غير معروف": "Unknown",
    "تم الحفظ": "Saved",
    "تعذر حفظ المفتاح": "Could not save the key",

}

_EN_TO_AR = {}
for _arabic, _english in _AR_TO_EN.items():
    _EN_TO_AR.setdefault(_english, _arabic)


def translate_text(value: object, language: str = "ar") -> str:
    """Translate an exact UI string. Unknown strings and user content pass through."""
    text = str(value or "")
    if str(language).lower() not in {"en", "english"}:
        return _EN_TO_AR.get(text, text)
    return _AR_TO_EN.get(text, text)


class InterfaceLanguageManager(QObject):
    """Apply exact-match translations to Qt controls and newly created UI objects."""

    SOURCE_PROPERTY = "_veio_i18n_source"
    LAST_PROPERTY = "_veio_i18n_last"

    def __init__(self, app, root: QWidget, language: str = "ar"):
        super().__init__(app)
        self.app = app
        self.root = root
        self.language = "ar"
        self.app.installEventFilter(self)
        self.set_language(language)

    @staticmethod
    def _remember(obj, current: str, attribute: str) -> str:
        source_key = f"_veio_i18n_{attribute}_source"
        last_key = f"_veio_i18n_{attribute}_last"
        source = getattr(obj, source_key, None)
        last = getattr(obj, last_key, None)
        if source is None or current != last:
            # A known English phrase assigned by runtime code is normalized
            # back to Arabic so a later language switch remains reversible.
            source = _EN_TO_AR.get(current, current)
            setattr(obj, source_key, source)
        return source

    def _set_text_value(self, obj, getter, setter, attribute: str) -> None:
        try:
            current = getter()
            source = self._remember(obj, str(current), attribute)
            rendered = translate_text(source, self.language)
            if rendered != current:
                setter(rendered)
            setattr(obj, f"_veio_i18n_{attribute}_last", rendered)
        except Exception:
            return

    def _translate_object(self, obj) -> None:
        if obj is None:
            return
        if isinstance(obj, QComboBox):
            original = getattr(obj, "_veio_i18n_items_source", None) or []
            last = getattr(obj, "_veio_i18n_items_last", None) or []
            while len(original) < obj.count():
                original.append(obj.itemText(len(original)))
            while len(last) < obj.count():
                last.append(None)
            for index in range(obj.count()):
                current = obj.itemText(index)
                if last[index] is not None and current != last[index]:
                    original[index] = _EN_TO_AR.get(current, current)
                rendered = translate_text(original[index], self.language)
                if current != rendered:
                    obj.setItemText(index, rendered)
                last[index] = rendered
            setattr(obj, "_veio_i18n_items_source", original)
            setattr(obj, "_veio_i18n_items_last", last)
        if isinstance(obj, QTabWidget):
            original_tabs = getattr(obj, "_veio_i18n_tabs_source", None) or []
            last_tabs = getattr(obj, "_veio_i18n_tabs_last", None) or []
            while len(original_tabs) < obj.count():
                original_tabs.append(obj.tabText(len(original_tabs)))
            while len(last_tabs) < obj.count():
                last_tabs.append(None)
            for index in range(obj.count()):
                current = obj.tabText(index)
                if last_tabs[index] is not None and current != last_tabs[index]:
                    original_tabs[index] = _EN_TO_AR.get(current, current)
                rendered = translate_text(original_tabs[index], self.language)
                if current != rendered:
                    obj.setTabText(index, rendered)
                last_tabs[index] = rendered
            setattr(obj, "_veio_i18n_tabs_source", original_tabs)
            setattr(obj, "_veio_i18n_tabs_last", last_tabs)
        if isinstance(obj, QAction):
            self._set_text_value(obj, obj.text, obj.setText, "text")
        if isinstance(obj, QMenu):
            self._set_text_value(obj, obj.title, obj.setTitle, "menu_title")
        if isinstance(obj, QWidget):
            self._set_text_value(obj, obj.windowTitle, obj.setWindowTitle, "window_title")
        if isinstance(obj, (QAbstractButton, QLabel, QGroupBox)):
            self._set_text_value(obj, obj.text, obj.setText, "text")
        if isinstance(obj, QLineEdit):
            self._set_text_value(obj, obj.placeholderText, obj.setPlaceholderText, "placeholder")
        if isinstance(obj, (QTextEdit, QPlainTextEdit)):
            self._set_text_value(obj, obj.placeholderText, obj.setPlaceholderText, "placeholder")
        if hasattr(obj, "toolTip") and hasattr(obj, "setToolTip"):
            self._set_text_value(obj, obj.toolTip, obj.setToolTip, "tooltip")
        if hasattr(obj, "accessibleName") and hasattr(obj, "setAccessibleName"):
            self._set_text_value(obj, obj.accessibleName, obj.setAccessibleName, "accessible")

    def _translate_tree(self, root=None) -> None:
        root = root or self.root
        if root is None:
            return
        direction = Qt.RightToLeft if self.language == "ar" else Qt.LeftToRight
        if isinstance(root, QWidget):
            root.setLayoutDirection(direction)
        try:
            widgets = root.findChildren(QWidget)
            descendants = root.findChildren(QObject)
        except Exception:
            widgets = []
            descendants = []
        for widget in widgets:
            widget.setLayoutDirection(direction)
        self._translate_object(root)
        for child in descendants:
            self._translate_object(child)

    def refresh(self, root=None) -> None:
        """Re-apply the current language after runtime code changes widget text."""
        self._translate_tree(root or self.root)

    def set_language(self, language: str) -> str:
        normalized = "en" if str(language).lower() in {"en", "english"} else "ar"
        self.language = normalized
        self._translate_tree()
        return normalized

    def _safe_translate_tree(self, root) -> None:
        try:
            self._translate_tree(root)
        except RuntimeError:
            # A transient Qt child can be deleted before the queued callback runs.
            return

    def eventFilter(self, watched, event):
        if event.type() in (QEvent.ChildAdded, QEvent.Show):
            candidate = event.child() if event.type() == QEvent.ChildAdded else watched
            if candidate is not None:
                QTimer.singleShot(0, lambda item=candidate: self._safe_translate_tree(item))
        return False


__all__ = ["InterfaceLanguageManager", "translate_text"]
