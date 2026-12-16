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


    # Skills, plugins and extension store
    "مركز الإضافات": "Extensions center",
    "متجر الإضافات والمكونات — VEIO": "Extensions and components store — VEIO",
    "متجر الإضافات والمكونات": "Extensions and components store",
    "اكتشف مهارات LUNA ومصادر الأدوات والإضافات. كل بطاقة توضح المصدر وطريقة الإضافة؛ ": "Discover LUNA skills, tool sources and extensions. Each card explains its source and how to add it; ",
    "لن يتم تثبيت أو تشغيل أي مكوّن لمجرد فتح المتجر.": "No component is installed or run just by opening the store.",
    "ابحث في الإضافات والمصادر...": "Search extensions and sources...",
    "كل الأنواع": "All types",
    "الصحة والعادات العامة": "Health and general habits",
    "المهارات": "Skills",
    "التسوق والمقارنة": "Shopping and comparison",
    "الترفيه والموسيقى": "Entertainment and music",
    "الأتمتة وسير العمل": "Automation and workflows",
    "السفر والتخطيط": "Travel and planning",
    "التواصل": "Communication",
    "التعلم والمذاكرة": "Learning and study",
    "تنظيم اليوم": "Daily planning",
    "خدمات Google": "Google services",
    "الملاحظات": "Notes",
    "المال والميزانية": "Money and budget",
    "المنزل الذكي": "Smart home",
    "الطعام والوجبات": "Food and meals",
    "التطوير والمشاريع": "Development and projects",
    "البحث والويب": "Research and web",
    "قواعد البيانات": "Databases",
    "التحكم في الكمبيوتر": "Computer control",
    "الإنتاجية والتقويم": "Productivity and calendar",
    "خوادم MCP": "MCP servers",
    "مراجع التطوير": "Development references",
    "إضافات Python": "Python extensions",
    "إضافة  ▾": "Add  ▾",
    "مصادر جاهزة للاستكشاف": "Sources ready to explore",
    "لا توجد نتائج مطابقة. جرّب كلمة بحث أو تصنيفًا آخر.": "No matching results. Try another search term or category.",
    "المتجر": "Store",
    "الإضافات المثبتة على جهازك": "Extensions installed on this device",
    "من هنا تراجع ما أضفته إلى VEIO وتنتقل إلى صفحة إدارة كل نوع.": "Review what you have added to VEIO and open the management page for each type.",
    "مهارات LUNA": "LUNA skills",
    "تعليمات ومهارات متاحة للمحادثة والمهام.": "Instructions and skills available for chat and tasks.",
    "إدارة المهارات": "Manage skills",
    "خوادم خارجية محفوظة في إعدادات التكاملات.": "External servers saved in Integrations settings.",
    "إدارة خوادم MCP": "Manage MCP servers",
    "إضافات محلية؛ تشغيلها يحتاج Eryx وموافقة منفصلة.": "Local extensions; running them requires Eryx and separate approval.",
    "إدارة إضافات Python": "Manage Python extensions",
    "التكاملات الأصلية ومحركات VEIO": "Native integrations and VEIO engines",
    "GitHub وGoogle Calendar والمتصفح وفاحص Windows ومحركات القدرات المدمجة.": "GitHub, Google Calendar, the browser, Windows inspector and built-in capability engines.",
    "المثبتة": "Installed",
    "إضافة مهارة من GitHub": "Add a skill from GitHub",
    "فحص المصدر ومعاينته": "Inspect and preview source",
    "إنشاء مهارة محلية": "Create a local skill",
    "أنشئ مسودة SKILL.md، أضف حالات تقييم، وافحصها قبل النشر.": "Create a SKILL.md draft, add evaluation cases and validate it before publishing.",
    "أو استورد مهارة من جهازك:": "Or import a skill from your device:",
    "مجلد Skill": "Skill folder",
    "ملف SKILL.md": "SKILL.md file",
    "مجلد Claude Plugin": "Claude Plugin folder",
    "فحص واستيراد من GitHub": "Inspect and import from GitHub",
    "ستظهر هنا بيانات المهارة ونتيجة فحص الأمان قبل التثبيت.": "The skill details and security scan will appear here before installation.",
    "تثبيت المهارة بعد المراجعة": "Install skill after review",
    "تحديث القائمة": "Refresh list",
    "المهارات المتاحة لـ LUNA": "Skills available to LUNA",
    "ابحث في اسم المهارة أو وصفها...": "Search skill names or descriptions...",
    "كل التصنيفات": "All categories",
    "برمجة وتطوير": "Programming and development",
    "تصميم وواجهات": "Design and interfaces",
    "بحث وتحليل": "Research and analysis",
    "إنتاجية ومهام": "Productivity and tasks",
    "صوت وصورة": "Audio and video",
    "أخرى": "Other",
    "صحة ورفاه": "Health and wellbeing",
    "التواصل والبريد": "Communication and email",
    "السفر والرحلات": "Travel and trips",
    "المشتريات ومقارنة المنتجات": "Shopping and product comparison",
    "المفضلة فقط": "Favorites only",
    "إضافة للمفضلة": "Add to favorites",
    "تحديث المهارة": "Update skill",
    "إزالة المحددة": "Remove selected",
    "تقييمك المحلي:": "Your local rating:",
    "اختر تقييمًا": "Choose a rating",
    "حفظ التقييم": "Save rating",
    "مصادر مفتوحة للاستكشاف": "Open sources to explore",
    "بحث في GitHub": "Search GitHub",
    "مستودعات المهارات": "Skill repositories",
    "المهارات التي تم العثور عليها": "Skills found",
    "اكتشف مهارات": "Discover skills",
    "بحث عن خوادم MCP": "Search for MCP servers",
    "مستودعات MCP التي عُثر عليها": "MCP repositories found",
    "فتح المستودع وقراءة README": "Open repository and read README",
    "تجهيز نموذج ربط يدوي": "Prepare manual connection form",
    "اكتشف خوادم MCP": "Discover MCP servers",
    "إضافات Python المثبتة": "Installed Python extensions",
    "إزالة الإضافة المحددة": "Remove selected extension",
    "تشغيل بموافقة منفصلة": "Run with separate approval",
    "مدخلات التشغيل — JSON فقط": "Run inputs — JSON only",
    "تسجيل خادم MCP مخصص": "Register a custom MCP server",
    "اسم الخادم الظاهر": "Visible server name",
    "استخدم OAuth 2.1 + PKCE بدل مفتاح API": "Use OAuth 2.1 + PKCE instead of an API key",
    "المعرّف": "ID",
    "عنوان MCP": "MCP endpoint",
    "اسم متغير المفتاح": "Key environment variable",
    "ترويسة المفتاح": "Key header",
    "بادئة المفتاح": "Key prefix",
    "متغير OAuth Client ID": "OAuth Client ID variable",
    "متغير OAuth Client Secret": "OAuth Client Secret variable",
    "طريقة مصادقة Token": "Token authentication method",
    "إضافة الخادم": "Add server",
    "تسجيل الدخول / الاتصال": "Sign in / connect",
    "فصل جلسة OAuth": "Disconnect OAuth session",
    "إزالة الخادم المحدد": "Remove selected server",
    "إزالة من المفضلة": "Remove from favorites",
    "مثبتة": "Installed",
    "مدمجة": "Built in",
    "إنشاء مهارة جديدة — VEIO": "Create a new skill — VEIO",
    "اكتب تعليمات المهارة، ثم أنشئ مسودة غير مفعّلة. ": "Write the skill instructions, then create an inactive draft. ",
    "أضف حالات تقييم واختبرها وراجع تقرير الأمان قبل النشر.": "Add evaluation cases, test them and review the security report before publishing.",
    "مثال: invoice-review": "Example: invoice-review",
    "متى ينبغي للونا استخدام هذه المهارة؟": "When should LUNA use this skill?",
    "اختياري: Windows 10/11 أو برامج محددة": "Optional: Windows 10/11 or specific applications",
    "اكتب خطوات العمل، المدخلات المطلوبة، وطريقة التحقق من النتيجة...": "Write the workflow steps, required inputs and how to verify the result...",
    "اسم المهارة (kebab-case):": "Skill name (kebab-case):",
    "الوصف:": "Description:",
    "الترخيص:": "License:",
    "التوافق:": "Compatibility:",
    "تعليمات المهارة:": "Skill instructions:",
    "حالات التقييم الاختيارية (JSON). اتركها فارغة لإنشاء المسودة أولًا.": "Optional evaluation cases (JSON). Leave blank to create the draft first.",
    "محرك إضافات Python غير متاح.": "Python extension engine is unavailable.",
    "وحدة التحقق الاختيارية غير متاحة في هذه النسخة.": "The optional verification module is unavailable in this build.",
    "استيراد إضافة موقّعة": "Import a signed extension",
    "استيراد حزمة Python موقّعة — VEIO": "Import a signed Python package — VEIO",
    "استيراد إضافة من إصدار GitHub موثّق": "Import an extension from a verified GitHub release",
    "ملفات الحزمة وهوية الناشر": "Package files and publisher identity",
    "اختر ملف ZIP الموقّع": "Choose the signed ZIP file",
    "اختر ملف .sigstore.json المصاحب": "Choose the matching .sigstore.json file",
    "اختيار ZIP": "Choose ZIP",
    "اختيار التوقيع": "Choose signature",
    "حزمة الإضافة": "Extension package",
    "ملف Sigstore": "Sigstore file",
    "مستودع GitHub": "GitHub repository",
    "اسم Workflow (خاصية name)": "Workflow name (name field)",
    "مسار ملف Workflow": "Workflow file path",
    "وسم الإصدار": "Release tag",
    "حدث GitHub": "GitHub event",
    "release فقط": "release only",
    "التحقق من التوقيع ومعاينة الإضافة": "Verify signature and preview extension",
    "تثبيت الحزمة بعد التحقق": "Install package after verification",
    "بيانات ناقصة": "Missing information",
    "نجح التحقق من توقيع وهوية الإصدار. راجع الكود قبل التثبيت.": "The release signature and identity are verified. Review the code before installation.",
    "تأكيد تثبيت حزمة موثّقة": "Confirm installation of verified package",
    "التشغيل ما زال يحتاج محرك Eryx وموافقة VEIO المنفصلة لكل تشغيل.": "Running still requires the Eryx engine and separate VEIO approval for each run.",
    "مدير الإضافات غير متاح في هذه النسخة؛ بقية إعدادات VEIO ستظل متاحة.": "The extension manager is unavailable in this build; the rest of VEIO settings remain available.",
    "مدير الإضافات غير متاح في هذه النسخة.": "The extension manager is unavailable in this build.",
    # Study center
    "مركز الدراسة — VEIO": "Study center — VEIO",
    "مركز الدراسة": "Study center",
    "توصيات دراستي": "My study recommendations",
    "راجع البطاقات المستحقة": "Review due flashcards",
    "راجع بطاقاتي": "Review my cards",
    "مهام خطة اليوم": "Today's plan tasks",
    "خطة اليوم": "Today's plan",
    "حصاد اليوم": "Today's progress",
    "المقررات": "Courses",
    "تقرير التقدم": "Progress report",
    "تقدمي الدراسي": "My study progress",
    "البطاقات والامتحانات": "Flashcards and exams",
    "اختبار تكيفي حسب مستواي": "Adaptive test based on my level",
    "اختبار تكيفي 10 أسئلة": "10-question adaptive test",
    "امتحان تشخيصي": "Diagnostic exam",
    "امتحان سريع 5 أسئلة": "5-question quick exam",
    "الخطط التكيفية": "Adaptive plans",
    "تحديث الخطة حسب تقدمي": "Update plan based on my progress",
    "دفتر الأخطاء": "Mistake notebook",
    "تدريب على أخطائي": "Practice my mistakes",
    "درس علاجي من أخطائي": "Remedial lesson from my mistakes",
    "خريطة الإتقان": "Mastery map",
    "درس علاجي للأضعف": "Remedial lesson for weaker topics",
    "تقييم مستوايا": "Assess my level",
    "ملف المتعلم": "Learner profile",
    "التقارير": "Reports",
    "المعلّم الذكي": "AI tutor",
    "متأخرة": "Overdue",
    "التوصيات الاستباقية متوقفة بأمر المستخدم.": "Proactive recommendations are paused by the user.",
    "⚠ ضعيف": "⚠ Weak",
    "ترتيب المراجعة المقترح حسب المتطلبات السابقة:": "Suggested review order based on prerequisites:",
    "لا متطلبات": "No prerequisites",
    "متقن ✔": "Mastered ✔",
    "لسه مش متقن": "Not mastered yet",
    "الإجابات بعد كشف الحل لا تُحتسب إتقانًا — الأرقام من محاولاتك الفعلية.": "Answers after revealing the solution do not count as mastery — figures come from your actual attempts.",
    "«احتمال الإتقان» تقدير BKT من إجاباتك المستقلة، ومعه درجة الثقة وحجم العينة.": "“Mastery probability” is a BKT estimate from your independent answers, with confidence and sample size.",
    "لسه مفيش إجابات مسجلة — ابدأ باختبار تشخيصي أو جلسة مع المعلّم.": "No answers have been recorded yet — start with a diagnostic test or a tutor session.",
    "مفيش خطط بعد — اكتب مثلًا: «خطة مذاكرة رياضيات امتحان 2027-01-20».": "No plans yet — for example, type: “Math study plan for exam 2027-01-20”.",
    "ابدأ الجلسة": "Start session",
    "أرسل الإجابة": "Submit answer",
    "تلميح المعلّم": "Tutor hint",
    "كشف الخطوة": "Reveal step",
    "إجابة المعلّم: ": "Tutor response: ",
    "إجابتك في الخطوة الحالية:": "Your answer for this step:",
    "اكتب ناتجك أو إجابتك هنا": "Enter your result or answer here",

    "معلّمك يشرح خطوة واحدة في كل مرة.": "Your tutor explains one step at a time.",
    "إغلاق": "Close",
    # Archive and local integrations status pages
    "الأرشيف الذكي": "Smart archive",
    "يحفظ الأرشيف محليًا على هذا الجهاز بيانات وصفية وبصمة الملف والوسوم فقط. ": "The archive stores only metadata, file hashes and tags locally on this device. ",
    "لا يحفظ محتوى الملفات ولا يحذفها أو ينقلها أو يرفعها.": "It does not store file contents, delete or move files, or upload them.",
    "ابحث باسم الملف أو مساره...": "Search by filename or path...",
    "فتح المجلد": "Open folder",
    "إضافة وسم": "Add tag",
    "إزالة السجل": "Remove record",
    "كشف التكرار": "Find duplicates",
    "بدون انتهاء": "No expiry",
    "حفظ سياسة الاحتفاظ": "Save retention policy",
    "معاينة/تنظيف السجلات المنتهية": "Preview / clean expired records",
    "الاحتفاظ بالأيام:": "Retention days:",
    "إضافة ملفات إلى الأرشيف": "Add files to archive",
    "تأكيد أرشفة الملفات": "Confirm file archiving",
    "حدد عنصرًا أولًا.": "Select an item first.",
    "الملف الأصلي غير موجود في مساره المسجل.": "The original file is missing from its recorded path.",
    "اسم الوسم:": "Tag name:",
    "تم تحديث الوسوم.": "Tags updated.",
    "تعذر تحديث الوسوم.": "Could not update tags.",
    "إزالة سجل الأرشيف": "Remove archive record",
    "تمت إزالة سجل الأرشيف فقط.": "Only the archive record was removed.",
    "تعذر إزالة السجل.": "Could not remove the record.",
    "لم يتم العثور على ملفات متطابقة بالبصمة.": "No files with matching hashes were found.",
    "الملفات المتطابقة": "Matching files",
    "تم حفظ سياسة الاحتفاظ بلا تاريخ انتهاء.": "Retention policy saved with no expiry date.",
    "لا توجد سجلات منتهية.": "No expired records.",
    "تنظيف سجلات الأرشيف": "Clean archive records",
    "لم يتم اختيار ملف بعد": "No file selected yet",
    "اختيار ملف من الجهاز": "Choose a file from this device",
    "إضافة إلى الأرشيف": "Add to archive",
    "وسوم الملف الجديد، افصل بينها بفاصلة (مثال: دراسة، مهم)": "Tags for the new file, separated by commas (e.g. study, important)",
    "استخراج النص وحفظه محليًا للبحث داخل محتوى المستند": "Extract text and save it locally for searching document contents",
    "ابحث باسم الملف أو مساره أو النص المستخرج…": "Search by filename, path or extracted text…",
    "تصفية حسب الوسم": "Filter by tag",
    "بحث": "Search",
    "وسوم العنصر المحدد": "Tags for selected item",
    "حفظ الوسوم": "Save tags",
    "عرض النص المستخرج": "View extracted text",
    "إزالة سجل الفهرس": "Remove index record",
    "سياسة الاحتفاظ بسجلات الأرشيف": "Archive record retention policy",
    "عدد الأيام — اتركه فارغًا للاحتفاظ بلا انتهاء": "Number of days — leave blank for no expiry",
    "حفظ السياسة": "Save policy",
    "معاينة السجلات المنتهية": "Preview expired records",
    "تنظيف السجلات المنتهية": "Clean expired records",
    "لا توجد عناصر تطابق البحث الحالي.": "No items match the current search.",
    "اختيار ملف لأرشفته": "Choose a file to archive",
    "كل الملفات (*.*)": "All files (*.*)",
    "اختر ملفًا أولًا.": "Choose a file first.",
    "تعذر فهرسة الملف": "Could not index file",
    "خطأ غير معروف": "Unknown error",
    "تمت فهرسة بيانات الملف فقط.": "Only file metadata was indexed.",
    "تمت إضافة الملف إلى الأرشيف.": "File added to the archive.",
    "النص المستخرج": "Extracted text",

    "تم حفظ الوسوم.": "Tags saved.",
    "لا يوجد تاريخ انتهاء تلقائي لسجلات الأرشيف.": "Archive records do not expire automatically.",
    "سياسة الاحتفاظ": "Retention policy",
    "معاينة الأرشيف": "Archive preview",
    "تنظيف الأرشيف": "Clean archive",
    # Semantic memory and integrations
    "محرك الذاكرة الدلالية غير متاح في هذه الجلسة.": "The semantic memory engine is unavailable in this session.",
    "لا توجد بيانات يمكن عرضها.": "There is no data to display.",
    "المخزن المحلي: الحذف الدقيق والتصدير متاحان.": "Local store: precise deletion and export are available.",
    "التكاملات وحالة الأنظمة": "Integrations and system status",
    "جاهز": "Ready",
    "يعمل الآن": "Running",
    "مُعدّ — يحتاج تشغيلًا": "Configured — needs activation",
    "متوقف": "Stopped",
    "غير مُدار حاليًا": "Not currently managed",
    "مكيّف داخل VEIO": "Adapted inside VEIO",
    "تنفيذ جزئي": "Partially implemented",
    "يحتاج إعدادًا": "Setup required",
    "يحتاج مفتاحًا": "Key required",
    "غير مدعوم": "Unsupported",
    "إعداد غير صالح": "Invalid configuration",
    "اختبار الاتصال": "Test connection",
    "سجل تشخيص محلي؛ لا ينفذ اتصالًا عند فتح هذه اللوحة.": "Local diagnostic log; opening this panel does not make a connection.",
    "موقوف في وضع الخصوصية الخاص — لا يتم اختبار أي اتصال خارجي.": "Paused in private mode — no external connections are tested.",
    "جارٍ الاختبار...": "Testing...",
    "الوضع الخاص يمنع اختبار اتصالات GitHub وGoogle Calendar وMCP.": "Private mode blocks tests of GitHub, Google Calendar and MCP connections.",
    "خطأ غير متوقع: ": "Unexpected error: ",
    # Advanced feature centers — groups 2 through 8
    "المجموعة متوقفة": "Feature group is disabled",
    "فعّل المجموعة الثانية من مركز المهارات أولًا.": "Enable Group 2 from the Skills Center first.",
    "المجموعة الثانية: الذكاء المتقدم — 12 ميزة": "Group 2: Advanced Intelligence — 12 features",
    "تشغيل كل ميزات المجموعة الثانية": "Enable all Group 2 features",
    "تفعيل هذه الميزة": "Enable this feature",
    "محاكاة القرارات": "Decision simulation",
    "الهدف من القرار": "Decision objective",
    "اكتب كل بديل في سطر مستقل (بديلان على الأقل)": "Enter each alternative on a separate line (at least two)",
    "محاكاة البدائل دون تنفيذ": "Simulate alternatives without executing",
    "الذكاء الاستباقي": "Proactive intelligence",
    "إنشاء موجز استباقي من ملفات المشروع": "Create a proactive briefing from project files",
    "الرؤية ثلاثية الأبعاد": "3D vision",
    "فحص متطلبات الكاميرا والرؤية": "Check camera and vision requirements",
    "مهندس الاختبارات": "Test engineer",
    "مسار الاختبارات داخل المشروع": "Test path inside the project",
    "تشغيل اختبارات المسار": "Run tests in this path",
    "أسلوب الحديث والنبرة": "Speaking style and tone",
    "رسمي": "Formal",
    "ودود": "Friendly",
    "مختصر": "Concise",
    "تقني": "Technical",
    "حفظ النبرة المختارة": "Save selected tone",
    "البحث الدلالي": "Semantic search",
    "ابحث في الذاكرة والمعرفة والمحادثات المحلية": "Search memory, knowledge and local conversations",
    "بحث شامل": "Search all",
    "مدير مساحة العمل": "Workspace manager",
    "اسم مساحة العمل الجديدة": "New workspace name",
    "إنشاء مساحة": "Create workspace",
    "عرض المساحات": "View workspaces",
    "الحارس الأمني": "Security guard",
    "الصق نصًا أو أمرًا تريد فحصه — تجنب وضع كلمات مرور حقيقية": "Paste text or a command to inspect — do not include real passwords",
    "فحص النص": "Inspect text",
    "المدرس الشخصي": "Personal tutor",
    "موضوع الدرس": "Lesson topic",
    "مبتدئ": "Beginner",
    "متقدم": "Advanced",
    "إنشاء خطة الدرس": "Create lesson plan",
    "استوديو الإنتاج الإبداعي": "Creative production studio",
    "وصف الفكرة": "Describe the idea",
    "مقال": "Article",
    "فيديو": "Video",
    "عرض تقديمي": "Presentation",
    "قصة": "Story",
    "خطة محتوى": "Content plan",
    "إنشاء مخطط إنتاج": "Create production outline",
    "وضع العمل دون إنترنت": "Offline mode",
    "فحص الأدوات المحلية وحالة الاتصال": "Check local tools and connection status",
    "مدير المشاريع المستقل": "Independent project manager",
    "هدف المشروع": "Project goal",
    "فعّل المجموعة الثالثة من مركز المهارات أولًا.": "Enable Group 3 from the Skills Center first.",
    "المجموعة الثالثة: قدرات التوسع والتعلم — 15 ميزة": "Group 3: Expansion and learning capabilities — 15 features",
    "تشغيل كل ميزات المجموعة الثالثة": "Enable all Group 3 features",
    "ذاكرة الأحداث الزمنية": "Temporal event memory",
    "فلترة الأحداث بكلمة أو موضوع (اختياري)": "Filter events by keyword or topic (optional)",
    "عرض الخط الزمني من بياناتك": "View timeline from your data",
    "وضع الوكيل المستقل": "Autonomous agent mode",
    "اكتب هدف المهمة": "Enter the task goal",
    "إنشاء خطة تنفيذ بانتظار موافقتك": "Create an execution plan awaiting your approval",
    "المحادثة الصوتية المستمرة": "Continuous voice conversation",
    "فحص إعداد الصوت الحالي": "Check current audio settings",
    "الهندسة العكسية للبرامج": "Software reverse engineering",
    "مسار ملف داخل مجلد المشروع": "File path inside the project folder",
    "تحليل ساكن للملف دون تشغيله": "Statically analyze the file without running it",
    "تنظيم الملفات التلقائي": "Automatic file organization",
    "مسار مجلد داخل المشروع": "Folder path inside the project",
    "معاينة النقل المقترح": "Preview proposed moves",
    "تنفيذ النقل بعد مراجعة المعاينة": "Apply moves after reviewing the preview",
    "تأكيد نقل الملفات": "Confirm file moves",
    "هل راجعت المعاينة وتوافق على نقل الملفات؟": "Have you reviewed the preview and approved moving the files?",
    "تطوير شخصية الأفاتار": "Avatar personality development",
    "هادئ": "Calm",
    "حيوي": "Energetic",
    "حفظ شخصية الأفاتار": "Save avatar personality",
    "مدير الوقت الذكي": "Smart time manager",
    "عنوان التذكير": "Reminder title",
    "حفظ التذكير": "Save reminder",
    "الباحث المتقدم على الإنترنت": "Advanced web researcher",
    "موضوع البحث": "Research topic",
    "تجهيز رابط البحث": "Prepare research link",
    "فتح البحث في المتصفح": "Open research in browser",
    "تمييز المتحدثين": "Speaker diarization",
    "فحص محركات تمييز المتحدثين": "Check speaker diarization engines",
    "منشئ البرامج الشخصي": "Personal software builder",
    "إنشاء هيكل مشروع آمن": "Create a safe project scaffold",
    "تحسين أداء الكمبيوتر": "Improve computer performance",
    "فحص الأداء والموارد (قراءة فقط)": "Inspect performance and resources (read-only)",
    "فهم المستندات المتقدم": "Advanced document understanding",
    "المسار الكامل للمستند": "Full document path",
    "استخراج وفهم محتوى المستند": "Extract and understand document content",
    "بيئة العمل الشخصية": "Personal workspace",
    "اسم مساحة العمل": "Workspace name",
    "المراجع الذاتي": "Self-reviewer",
    "فحص سلامة المشروع": "Check project integrity",
    "نظام التوسع المفتوح": "Open extension system",
    "اسم الإضافة": "Extension name",
    "وصف الإضافة": "Extension description",
    "تسجيل بيانات الإضافة": "Register extension details",
    "عرض الإضافات": "View extensions",
    "فعّل المجموعة السادسة من مركز المهارات أولاً.": "Enable Group 6 from the Skills Center first.",
    "المجموعة السادسة: الحوكمة والتعلم — 16 ميزة": "Group 6: Governance and learning — 16 features",
    "تشغيل كل ميزات المجموعة السادسة": "Enable all Group 6 features",
    "تعذّر تنفيذ الميزة": "Could not execute feature",
    "الحماية الحرارية": "Thermal protection",
    "قيّم عينات حرارة تجريبية": "Evaluate sample temperature readings",
    "التعلّم من تصحيحات المستخدم": "Learn from user corrections",
    "عرض التصحيحات المحفوظة": "View saved corrections",
    "تتبع أسباب القرارات": "Track decision rationale",
    "عرض القرارات المسجّلة": "View recorded decisions",
    "ذاكرة العلاقات بين الملفات": "File relationship memory",
    "عرض علاقات الملفات": "View file relationships",
    "مدير جلسات العمل": "Work session manager",
    "عرض جلسات العمل": "View work sessions",
    "التوثيق التلقائي": "Automatic documentation",
    "ولّد توثيق main.py": "Generate main.py documentation",
    "التنبؤ بنتائج الأوامر": "Predict command outcomes",
    "اكتب أمرًا: مثال: rm -rf /": "Enter a command, e.g. rm -rf /",
    "توقّع نتيجة الأمر": "Predict command outcome",
    "مدير أهداف طويلة المدى": "Long-term goals manager",
    "عرض الأهداف": "View goals",
    "التطور القائم على النتائج": "Outcome-driven improvement",
    "عرض أقوى القواعد": "View strongest rules",
    "كشف التهديدات المتقدمة": "Advanced threat detection",
    "الصق نصًا لفحصه": "Paste text to inspect",
    "افحص النص": "Inspect text",
    "حارس سلسلة التوريد": "Supply-chain guard",
    "اسم حزمة: مثال: requests": "Package name, e.g. requests",
    "افحص الحزمة": "Inspect package",
    "حوكمة البيانات والخصوصية": "Data and privacy governance",
    "نص يحتوي بريدًا أو رقم بطاقة": "Text containing an email or card number",
    "صنّف وأخفِ البيانات الحساسة": "Classify and mask sensitive data",
    "مدرّب تطوير المهارات": "Skills development coach",
    "اعرض خطة التطوير": "Show development plan",
    "كاشف التراجع في الذكاء": "Intelligence regression detector",
    "عرض خطوط الأساس": "View baselines",
    "محرك الاختبار العدائي": "Adversarial test engine",
    "لا أستطيع تنفيذ هذا الطلب.": "I cannot execute this request.",
    "شغّل الاختبارات العدائية على مجيب آمن": "Run adversarial tests against a safe responder",
    "مركز تفسير الأداء": "Performance interpretation center",
    "فسّر تقرير أداء تجريبي": "Interpret a sample performance report",
    "فعّل المجموعة السابعة من مركز المهارات أولًا.": "Enable Group 7 from the Skills Center first.",
    "المجموعة السابعة: الاستمرارية والتحقق — 16 ميزة": "Group 7: Continuity and verification — 16 features",
    "تشغيل كل ميزات المجموعة السابعة": "Enable all Group 7 features",
    "مدير النسخ الاحتياطي الذكي": "Smart backup manager",
    "خطّط جدول نسخ احتياطي لعيّنات المشروع": "Plan a backup schedule for project samples",
    "سياسة الاحتفاظ GFS": "GFS retention policy",
    "شغّل سياسة الاحتفاظ على 14 لقطة": "Apply the retention policy to 14 snapshots",
    "مركز الإشعارات الذكي": "Smart notifications center",
    "اكتمل الفحص": "Inspection completed",
    "لا توجد مشاكل": "No issues found",
    "أرسل إشعارًا عاديًا": "Send a normal notification",
    "أثناء ساعات الهدوء": "During quiet hours",
    "فعّل الهدوء من 23 إلى 7": "Enable quiet hours from 23:00 to 07:00",
    "الملخّص المجمّع": "Grouped summary",
    "اعرض ملخّص الإشعارات المؤجلة": "Show deferred notification summary",
    "التعافي الذاتي": "Self-recovery",
    "سجّل مكوّنًا وافحص صحته": "Register a component and check its health",
    "مقياس الثقة والشك": "Confidence and doubt meter",
    "الاختبار ينجح": "The test passes",
    "قيّم ادعاءً بأدلّة متعددة": "Evaluate a claim using multiple sources of evidence",
    "إدارة فروع التجارب": "Experiment branch manager",
    "تسلسل جديد": "New sequence",
    "قارن فرعي تجربة على مقياس الدقة": "Compare two experiment branches using an accuracy metric",
    "إثبات إنجاز المهام": "Task completion evidence",
    "توصيل ميزة": "Wire a feature",
    "كود مكتوب": "Code written",
    "اختبار ناجح": "Test passed",
    "تمت الكتابة": "Written",
    "17 اختبار ناجح": "17 tests passed",
    "أنشئ مهمة وأرفق الأدلّة وتحقّق": "Create a task, attach evidence and verify it",
    "مدير التحديثات الذكي": "Smart updates manager",
    "قيّم تحديثًا رئيسيًا 1.2.3 → 2.0.0": "Evaluate a major update 1.2.3 → 2.0.0",
    "سجل تجارب المستخدم": "User experiment log",
    "جرّبنا بحث pdf": "We tried PDF search",
    "أمر مركب": "Compound command",
    "سجّل تجربتين واعرض الملخّص": "Record two experiments and show the summary",
    "الأوامر المركبة الطبيعية": "Natural compound commands",
    "اكتب أمرًا مركبًا: مثال: افتح المتصفح ثم حمّل التقرير": "Enter a compound command, e.g. open the browser then download the report",
    "حلّل الأمر المركب": "Analyze compound command",
    "الاستنتاج عبر الخبرات": "Inference across experiences",
    "المشروع بطيء عند فتح التقرير": "The project is slow when opening the report",
    "فعّل التخزين المؤقت للتقرير": "Enable report caching",
    "أضف خبرة واطلب حلًّا مشابهًا": "Add an experience and request a similar solution",
    "محرك الاكتشاف المستقل": "Independent discovery engine",
    "تحسين البحث في الملفات المحلية": "Improve local file search",
    "خطّط اكتشافًا داخل نطاق آمن": "Plan discovery within a safe scope",
    "الاستمرارية الشخصية": "Personal continuity",
    "صبور": "Patient",
    "مصّري": "Egyptian",
    "احفظ حالة الشخصية واعرض الفروق": "Save personality state and show differences",
    "محرك التحقق من الحقيقة": "Truth verification engine",
    "اكتب ادعاءً: مثال: الأداء تحسّن 40%": "Enter a claim, e.g. performance improved by 40%",
    "تحقّق من الادعاء": "Verify claim",
    "الحوار حسب الموقف": "Context-aware conversation",
    "جرّب نمط التركيز وسياسة المقاطعة": "Try focus mode and interruption policy",
    "الاستمرارية بعد الكوارث": "Disaster recovery continuity",
    "انقطاع كهرباء": "Power outage",
    "أنشئ نقطة استرجاع وخطة تعافٍ": "Create a restore point and recovery plan",
    "مدير الإصدارات الاحترافي": "Professional release manager",
    "feat(group7): ميزات الاستمرارية": "feat(group7): continuity features",
    "fix: إصلاح مصفوفة التتبع": "fix: repair traceability matrix",
    "docs: تحديث دليل الإصدار": "docs: update release guide",
    "ترقيم إصدار وولّد سجل تغييرات": "Version a release and generate a changelog",
    "فعّل المجموعة الثامنة من مركز المهارات أولًا.": "Enable Group 8 from the Skills Center first.",
    "المجموعة الثامنة: البيئة والاستقلال — 25 ميزة": "Group 8: Environment and autonomy — 25 features",
    "تشغيل كل ميزات المجموعة الثامنة": "Enable all Group 8 features",
    "مختبر المحاكاة العلمية": "Scientific simulation lab",
    "سرعة البحث": "Search speed",
    "الفرضية: التخزين المؤقت يسرّع البحث": "Hypothesis: caching speeds up search",
    "شغّل محاكاة بثلاث تجارب واختم النتيجة": "Run a simulation with three experiments and summarize the result",
    "الواجهة المتكيفة": "Adaptive interface",
    "سجّل استخدام «بحث» ثلاث مرات واقترح الترتيب المتكيف": "Record three uses of “Search” and suggest an adaptive order",
    "مختبر البحث والاكتشاف": "Research and discovery lab",
    "إزاي نسرّع الفهرسة؟": "How can we speed up indexing?",
    "خطّط بحثًا داخل نطاق آمن": "Plan research within a safe scope",
    "مدير الحقوق والمصادر": "Rights and sources manager",
    "مكتبة مفتوحة": "Open library",
    "سجّل مصدرًا برخصة MIT واحكم على إعادة التوزيع": "Register an MIT-licensed source and assess redistribution",
    "خريطة تطور LOKY": "LOKY evolution map",
    "اكتمال المجموعة الثامنة": "Group 8 completion",
    "سجّل إنجازًا واعرض خريطة التطور": "Record an achievement and show the evolution map",
    "مدير استهلاك الموارد": "Resource usage manager",
    "تتبّع استهلاك مكوّنين واعرض تقرير الميزانية": "Track two components and show the resource budget report",
    "مختبر توافق البرامج": "Software compatibility lab",
    "حزمة": "Package",
    "افحص توافق حزمة مع بايثون المحلي": "Check package compatibility with local Python",
    "نظام الصلاحيات الذكي": "Smart permissions system",
    "مستخدم": "User",
    "تشغيل": "Run",
    "امنح صلاحية تشغيل وجرّب رفضها لدور أعلى": "Grant run permission and test rejection for a higher-privilege role",
    "الحلول المتوازية": "Parallel solutions",
    "تسريع البحث": "Speed up search",
    "مسار سريع": "Fast path",
    "مسار آمن": "Safe path",
    "قارن مسارين ورتّبهما بالمعادلة": "Compare two paths and rank them using the formula",
    "اكتشاف الاعتماديات الخفية": "Hidden dependency discovery",
    "افحص اعتماديات كود نموذجي": "Inspect dependencies in sample code",
    "بيئة تجارب معزولة": "Isolated experiment environment",
    "معزولة": "Isolated",
    "راجع خطة فيها مسار مسموح وآخر مرفوض": "Review a plan with one allowed path and one denied path",
    "الإدراك الزمني وتنبؤ سير العمل": "Temporal perception and workflow prediction",
    "بناء": "Build",
    "تحليل": "Analyze",
    "توليد": "Generate",
    "اختبار": "Test",
    "سجّل ثلاث خطوات وتنبّأ بالاتجاه ومدة البناء": "Record three steps and predict direction and build duration",
    "الاستقلال التدريجي": "Gradual autonomy",
    "اضبط مستوى استقلال محدود وجرّب رفض حذف البيانات": "Set limited autonomy and test denial of data deletion",
    "نموذج العالم الرقمي": "Digital world model",
    "الباب": "Door",
    "حالة": "State",
    "مفتوح": "Open",
    "النافذة": "Window",
    "مغلق": "Closed",
    "حدّث كيانين واقترب بفلتر من نموذج العالم": "Update two entities and query the world model with a filter",
    "مختبر تطوير الذات": "Self-development lab",
    "بايثون": "Python",
    "أضف مهارة وتدرّب واعرض خطة التطوير": "Add a skill, practice and view the development plan",
    "الشخصية الديناميكية المتطورة": "Evolving dynamic personality",
    "طبّق أثر تفاعل واعرض لقطة الشخصية": "Apply an interaction effect and show a personality snapshot",
    "التواصل التعبيري المتكامل": "Expressive communication",
    "جاهز للبدء": "Ready to start",
    "صُغ رسالة بنبرة ملحّة": "Compose a message with an urgent tone",
    "مركز القيادة الشامل": "Unified command center",
    "الشبكة": "Network",
    "سجّل نظامين واعرض قرار التصعيد": "Register two systems and show the escalation decision",
    "استوديو تطوير الألعاب": "Game development studio",
    "لعبة التعلم": "Learning game",
    "قفز": "Jump",
    "رمي": "Throw",
    "صمّم لعبة بآليتين واعرض تقرير التوازن": "Design a game with two mechanics and show the balance report",
    "مخرج الفيديو الذكي": "Smart video director",
    "شرح الميزات": "Feature walkthrough",
    "مقدمة": "Introduction",
    "شرح": "Explanation",
    "خطّط لوحة عمل فيديو من مشهدين": "Plan a two-scene video storyboard",
    "سجل القرارات والنتائج الشخصية": "Personal decisions and outcomes log",
    "استخدام التخزين المؤقت": "Use caching",
    "تحسين السرعة": "Improve speed",
    "سجّل قرارًا وراجعه واعرض نسبة الدقة": "Record a decision, review it and show the accuracy rate",
    "مهندس التثبيت والتجهيز الذاتي": "Self-setup and installation engineer",
    "الواجهة": "Interface",
    "رتّب تثبيت ثلاثة مكوّنات مع خطة تراجع": "Sequence installation of three components with a rollback plan",
    "مختبر الإضافات المعزول": "Isolated extensions lab",
    "قارئ": "Reader",
    "راجع تشغيل إضافة: صلاحية مسموحة وأخرى مرفوضة": "Review an extension run with one allowed permission and one denied permission",
    "مركز التحكم الكامل في البيانات": "Full data control center",
    "ملاحظات": "Notes",
    "بيانات شخصية": "Personal data",
    "صنّف سجلّين واعرض جرد البيانات": "Classify two records and show the data inventory",
    "نظام سهولة الوصول والتفاعل": "Accessibility and interaction system",
    "افتراضي": "Default",
    "احفظ ملفًا وافحص مكوّنًا فيه مخالفات وصول": "Save a profile and inspect a component with accessibility violations",
    "مركز مهارات VEIO": "VEIO Skills Center",
    "نظرة عامة والميزات": "Overview and features",
    "قبول كل الميزات": "Accept all features",
    "تفعيل مفاتيح الميزات المتاحة في نطاق الكمبيوتر؛ لا يمنح صلاحيات الكاميرا أو التحكم تلقائيًا.": "Enable available feature flags in the computer scope; this does not automatically grant camera or control permissions.",
    "فتح المهارات التشغيلية والمجموعات المنفذة  ←": "Open operational skills and implemented groups  ←",
    "فتح أدوات المجموعة الأولى: الموديلات والمهام والمهارات والمراقبة والنسخ الاحتياطي والمساعدون والمعرفة ومصنع المهارات": "Open Group 1 tools: models, tasks, skills, monitoring, backups, assistants, knowledge and skill builder",
    "فتح المجموعة الثانية: الذكاء المتقدم ←": "Open Group 2: Advanced Intelligence ←",
    "فتح المجموعة الثالثة: قدرات التوسع والتعلم ←": "Open Group 3: Expansion and learning ←",
    "فتح المجموعة الرابعة: إضافات JARVIS ←": "Open Group 4: JARVIS extensions ←",
    "فتح المجموعة الخامسة: المرونة والقياس ←": "Open Group 5: Resilience and measurement ←",
    "فتح المجموعة السادسة: الحوكمة والتعلم ←": "Open Group 6: Governance and learning ←",
    "فتح المجموعة السابعة: الاستمرارية والتحقق ←": "Open Group 7: Continuity and verification ←",
    "فتح المجموعة الثامنة: البيئة والاستقلال ←": "Open Group 8: Environment and autonomy ←",
    "فتح المجموعة التاسعة: الأنوية المحلية ←": "Open Group 9: Local cores ←",
    "فتح المجموعة العاشرة: المختبرات والخطط ←": "Open Group 10: Labs and plans ←",
    "فتح القدرات الإضافية: عقل لونا الموصول ←": "Open additional capabilities: connected LUNA mind ←",
    "فتح المجموعة الحادية عشرة: الأجهزة والإدراك ←": "Open Group 11: Devices and perception ←",
    "فتح المجموعة الثانية عشرة: الملفات والوقت والتشخيص ←": "Open Group 12: Files, time and diagnostics ←",
    "فتح المجموعة الثالثة عشرة: الأرشيف والحقوق والأدلة ←": "Open Group 13: Archive, rights and evidence ←",
    "تشغيل ميزات المجموعة الأولى (القديمة)": "Enable Group 1 legacy features",
    "تشغيل ميزات المجموعة الثانية": "Enable Group 2 features",
    "تشغيل ميزات المجموعة الثالثة": "Enable Group 3 features",
    "تشغيل ميزات المجموعة الرابعة": "Enable Group 4 features",
    "تشغيل ميزات المجموعة الخامسة": "Enable Group 5 features",
    "تشغيل ميزات المجموعة السادسة": "Enable Group 6 features",
    "تشغيل ميزات المجموعة السابعة": "Enable Group 7 features",
    "تشغيل ميزات المجموعة الثامنة": "Enable Group 8 features",
    "تشغيل ميزات المجموعة التاسعة": "Enable Group 9 features",
    "تشغيل ميزات المجموعة العاشرة": "Enable Group 10 features",
    "تشغيل القدرات الإضافية الموصولة": "Enable connected additional capabilities",
    "تشغيل ميزات المجموعة الحادية عشرة": "Enable Group 11 features",
    "تشغيل ميزات المجموعة الثانية عشرة": "Enable Group 12 features",
    "تشغيل ميزات المجموعة الثالثة عشرة": "Enable Group 13 features",
    "تأكيد قبول كل الميزات": "Confirm acceptance of all features",
    "هذه الإجراءات ستظل تحتاج موافقة منفصلة، والميزات التي تحتاج إعدادًا لن تعمل قبل إكماله.": "These actions still require separate approval, and features needing setup will not work until setup is complete.",
    "تم تفعيل الميزات": "Features enabled",
    "تعذر التفعيل": "Could not enable features",
    "المجموعة الأولى · الأساسيات": "Group 1 · Fundamentals",
    "المجموعة الثانية · الذكاء المتقدم": "Group 2 · Advanced Intelligence",
    "المجموعة الثالثة · التوسع والتعلم": "Group 3 · Expansion and learning",
    "المجموعة الرابعة · إضافات JARVIS": "Group 4 · JARVIS extensions",
    "المجموعة الخامسة · المرونة والقياس": "Group 5 · Resilience and measurement",
    "المجموعة السادسة · الحوكمة والتعلم": "Group 6 · Governance and learning",
    "المجموعة السابعة · الاستمرارية والتحقق": "Group 7 · Continuity and verification",
    "المجموعة الثامنة · البيئة والاستقلال": "Group 8 · Environment and autonomy",
    "المجموعة التاسعة · الأنوية المحلية": "Group 9 · Local cores",
    "المجموعة العاشرة · المختبرات والخطط": "Group 10 · Labs and plans",
    "القدرات الإضافية · عقل لونا الموصول": "Additional capabilities · Connected LUNA mind",
    "المجموعة الحادية عشرة · الأجهزة والإدراك": "Group 11 · Devices and perception",
    "المجموعة الثانية عشرة · الملفات والوقت والتشخيص": "Group 12 · Files, time and diagnostics",
    "المجموعة الثالثة عشرة · الأرشيف والحقوق والأدلة": "Group 13 · Archive, rights and evidence",
    "تُجهّز أدوات المجموعة عند فتح هذا التبويب أول مرة.": "Group tools are prepared the first time you open this tab.",
    "تعذر إنشاء صفحة المجموعة.": "Could not create the group page.",
    "تعذر تجهيز المجموعة: ": "Could not prepare group: ",
    "فعّل المجموعة الرابعة من مركز المهارات أولًا.": "Enable Group 4 from the Skills Center first.",
    "المجموعة الرابعة: إضافات JARVIS — 8 ميزات": "Group 4: JARVIS extensions — 8 features",
    "إضافات JARVIS المحلية. لكل ميزة مفتاح مستقل. الأتمتة لا تعمل في الخلفية ولا تنفذ إجراءات حساسة دون مراجعة صريحة.": "Local JARVIS extensions. Each feature has its own switch. Automation does not run in the background or perform sensitive actions without explicit review.",
    "تشغيل كل ميزات المجموعة الرابعة": "Enable all Group 4 features",
    "مركز القيادة الموحد": "Unified command center",
    "عرض حالة LOKY والمجموعات": "View LOKY and group status",
    "الإدراك السياقي المترابط": "Connected contextual awareness",
    "موضوع أو سياق اختياري": "Optional topic or context",
    "جمع مصادر السياق المحلية": "Collect local context sources",
    "محرك الأتمتة القائم على الأحداث": "Event-driven automation engine",
    "اسم القاعدة": "Rule name",
    "الحدث": "Event",
    "الإجراء المقترح": "Proposed action",
    "حفظ قاعدة (متوقفة افتراضيًا)": "Save rule (disabled by default)",
    "عرض القواعد": "View rules",
    "استمرارية المهام واستعادتها": "Task continuity and recovery",
    "عنوان المهمة": "Task title",
    "قيد التخطيط": "Planning",
    "قيد التنفيذ": "In progress",
    "مكتملة": "Completed",
    "متوقفة": "Paused",
    "ملاحظات أو آخر نقطة وصلت إليها": "Notes or last completed point",
    "حفظ نقطة استعادة": "Save recovery point",
    "عرض نقاط الاستعادة": "View recovery points",
    "التشخيص السببي للأعطال": "Causal failure diagnostics",
    "الصق رسالة الخطأ أو اشرح العطل": "Paste the error message or describe the issue",
    "تحليل الأسباب المحتملة": "Analyze possible causes",
    "طبقة التحكم الموحدة بالتطبيقات": "Unified application control layer",
    "عرض التطبيقات والعمليات الحالية (قراءة فقط)": "View current applications and processes (read-only)",
    "HUD عائمة على سطح المكتب": "Floating desktop HUD",
    "فحص حالة ومتطلبات HUD": "Check HUD status and requirements",
    "إدارة أولويات وموارد المهام": "Task priority and resource manager",
    "فحص موارد الجهاز والعمليات": "Inspect device resources and processes",
    "فعّل المجموعة الخامسة من مركز المهارات أولًا.": "Enable Group 5 from the Skills Center first.",
    "المجموعة الخامسة: المرونة والقياس — 8 ميزات": "Group 5: Resilience and measurement — 8 features",
    "تشغيل كل ميزات المجموعة الخامسة": "Enable all Group 5 features",
    "التنبؤ بالمشكلات والمخاطر": "Predict problems and risks",
    "الصق آخر سجل أخطاء للتحليل": "Paste the latest error log for analysis",
    "حلّل المخاطر المحتملة": "Analyze potential risks",
    "الوعي بتغير النشاط": "Activity change awareness",
    "شرح: هذه الميزة تعمل تلقائيًا من عينات النشاط": "Explanation: this feature operates automatically from activity samples",
    "التحكم بإيماءات اليد": "Hand gesture control",
    "عرض الإيماءات المسجلة": "View recorded gestures",
    "التقاط لقطة توأم للمشروع": "Capture a project twin snapshot",
    "البحث الطبيعي عن الملفات": "Natural-language file search",
    "ابحث بالعربي: مثال: محاضرة pdf": "Search in Arabic, e.g. lecture pdf",
    "ابحث في ملفات المشروع": "Search project files",
    "حارس جودة الكود": "Code quality guard",
    "افحص جودة ملفات المشروع": "Inspect project file quality",
    # Holographic Control Room
    "مركز الذكاء": "AI center",
    "المزوّد والنموذج الحالي": "Current provider and model",
    "حالة العارض والحركة": "Renderer and motion status",
    "الصوت والاستماع": "Audio and listening",
    "الرد الصوتي وكلمة التنشيط": "Voice replies and wake word",
    "الوكيل والمهام": "Agent and tasks",
    "عمليات الوكيل ومجلس المراجعة": "Agent operations and review board",
    "توفر مخزن الذاكرة التكيفي": "Adaptive memory store availability",
    "الخصوصية والأمان": "Privacy and security",
    "وضع الخصوصية وإيقاف الطوارئ": "Privacy mode and emergency stop",
    "موارد الجهاز": "Device resources",
    "استهلاك المعالج والذاكرة": "CPU and memory usage",
    "غير متاح": "Unavailable",

    "مركز مراقبة محلي لحالة VEIO وLUNA — البيانات تُقرأ من التطبيق نفسه.": "A local dashboard for VEIO and LUNA — data is read directly from the running app.",
    "فتح المحادثة": "Open chat",
    "الرؤية والصور": "Vision and images",
    "إظهار LUNA العائمة": "Show floating LUNA",

    "إظهار كل اللوحات": "Show all panels",
    "تفعيل إيقاف الطوارئ": "Enable emergency stop",
    "إلغاء المهمة الحالية": "Cancel current task",
    "إغلاق الغرفة": "Close room",
    "الحالة تتحدث تلقائيًا.": "Status updates automatically.",
    "إخفاء اللوحة — تُستعاد من أزرار التحكم السريع": "Hide panel — restore it using Quick Controls",
    "كل اللوحات مخفية — استخدم زر «إظهار كل اللوحات».": "All panels are hidden — use “Show all panels”.",
    "تحريك لليمين": "Move right",
    "تحريك لليسار": "Move left",
    "إخفاء اللوحة": "Hide panel",
    "تم إظهار كل اللوحات.": "All panels are visible.",
    "تم إرسال الأمر.": "Command sent.",
    "إلغاء إيقاف الطوارئ": "Disable emergency stop",
    "آخر تحديث ناجح من حالة التطبيق.": "Last successful update from application state.",
    "تعذر تنفيذ الأمر": "Could not execute command",
    "تعذر تحديث الحالة": "Could not refresh status",
    "متوسط": "Intermediate",
    "إنشاء مشروع": "Create project",
    "عرض المشاريع": "View projects",
    "تقرير": "Report",
    "سجل-1": "Record-1",
    "سجل-2": "Record-2",
    "افتح أدوات المجموعة الأولى: الموديلات والمهام والمهارات والمراقبة والنسخ الاحتياطي والمساعدون والمعرفة ومصنع المهارات": "Open Group 1 tools: models, tasks, skills, monitoring, backups, assistants, knowledge and skill builder",
    "تعذر تنفيذ الميزة": "Could not execute feature",
    "عرض اللقطات المحفوظة": "View saved snapshots",
    "مجلس الخبراء": "Expert council",
    "عرض أعضاء المجلس": "View council members",
    "التوأم الرقمي للكمبيوتر": "Computer digital twin",
    "التقط لقطة توأم للمشروع": "Capture a digital twin snapshot of the project",
    # Remaining feature groups in main.py — Groups 1 and 9–13, plus connected capabilities
    "فعّل ميزات المجموعة الأولى من مركز المهارات أولًا.": "Enable Group 1 features from the Skills Center first.",
    "المجموعة الأولى: الأساسيات — 8 ميزات تشغيلية": "Group 1: Fundamentals — 8 operational features",
    "المجموعة الأولى — كل تبويب يحتوي أدوات فعلية. الإضافات والمهارات لا تشغّل أكوادًا خارجية؛ التنفيذ محصور في الإجراءات المحلية المسموح بها.": "Group 1 — each tab contains real tools. Extensions and skills do not run external code; execution is limited to permitted local actions.",
    "مفاتيح تشغيل مستقلة لميزات المجموعة الأولى": "Independent feature switches for Group 1",
    "١. الموديلات والمزودون": "1. Models and providers",
    "اسم المزود مثل Groq / OpenAI": "Provider name, e.g. Groq / OpenAI",
    "اسم الموديل": "Model name",
    "رابط API اختياري https://...": "Optional API URL: https://...",
    "اسم متغير المفتاح فقط مثل GROQ_API_KEY": "Key environment variable name only, e.g. GROQ_API_KEY",
    "إضافة موديل": "Add model",
    "حذف المحدد": "Delete selected",
    "تعيين كموديل نشط": "Set as active model",
    "تم التسجيل": "Registered",
    "تنبيه": "Notice",
    "لم يتم حفظ مفتاح سري؛ يتم قراءة المفتاح من متغير البيئة عند الحاجة.": "No secret key was saved; the key is read from the environment variable when needed.",
    "تعذر إضافة الموديل": "Could not add model",
    "حذف موديل": "Delete model",
    "اختر الموديل:": "Choose model:",
    "الموديل لم يعد موجودًا في السجل.": "The model no longer exists in the registry.",
    "تم حذف السجل، لكن تعذر إعادة الموجّه إلى الإعداد الافتراضي. راجع اختيار المزود.": "The record was deleted, but the router could not be restored to its default. Review the provider selection.",
    "تفعيل موديل": "Activate model",
    "اختر الموديل والمزود:": "Choose model and provider:",
    "المزود النشط": "Active provider",
    "الموديل النشط": "Active model",
    "متغير المفتاح": "Key environment variable",
    "لا يحتاج مفتاحًا": "No key required",
    "المفتاح متاح": "Key available",
    "ملاحظة": "Note",
    "لم يتم حفظ أي قيمة سرية داخل ملفات المشروع.": "No secret value was saved inside project files.",
    "تعذر تفعيل الموديل": "Could not activate model",
    "٢. المهام المركبة": "2. Compound tasks",
    "اسم المهمة": "Task name",
    "فحص موارد الجهاز": "Check device resources",
    "بحث الذاكرة": "Search memory",
    "بحث المعرفة": "Search knowledge",
    "نص البحث (يُستخدم مع البحث فقط)": "Search text (used only with search)",
    "مهمة جديدة": "New task",
    "كل سطر في الخطة يجب أن يحتوي اسم الخطوة | الإجراء | نص البحث": "Each plan line must contain: step name | action | search text",
    "تم إنشاء المهمة": "Task created",
    "بانتظار الضغط على تنفيذ": "Waiting for Execute to be pressed",
    "تعذر إنشاء المهمة": "Could not create task",
    "تعذر تنفيذ المهمة": "Could not execute task",
    "إنشاء خطة المهمة": "Create task plan",
    "تنفيذ الخطوة": "Execute step",
    "٣. المهارات وإعادة التشغيل": "3. Skills and restart",
    "اسم المهارة": "Skill name",
    "وصف المهارة": "Skill description",
    "عبارة البحث (اختياري)": "Search phrase (optional)",
    "تعذر التسجيل": "Could not register",
    "لا توجد مهارات مسجلة.": "No skills registered.",
    "تشغيل مهارة": "Run skill",
    "اختر مهارة:": "Choose skill:",
    "تعذر التشغيل": "Could not run",
    "تسجيل مهارة": "Register skill",
    "٤. مراقبة الكمبيوتر": "4. Computer monitoring",
    "تحديث حالة الجهاز والعمليات": "Refresh device and process status",
    "٥. النسخ الاحتياطي والاستعادة": "5. Backup and restore",
    "تم إنشاء النسخة: ": "Backup created: ",
    "فشل النسخ الاحتياطي": "Backup failed",
    "تأكيد الاستعادة": "Confirm restore",
    "الاستعادة قد تستبدل ملفات حالية. هل أنشأت نسخة احتياطية حديثة وتريد المتابعة؟": "Restoring may replace current files. Have you created a recent backup and do you want to continue?",
    "فشلت الاستعادة": "Restore failed",
    "إنشاء نسخة": "Create backup",
    "استعادة المحدد": "Restore selected",
    "تحديث النسخ": "Refresh backups",
    "٦. فريق المساعدين": "6. Assistant team",
    "تفعيل المساعد المختار": "Activate selected assistant",
    "٧. خريطة المعرفة": "7. Knowledge map",
    "بناء الخريطة من الذاكرة المحلية": "Build map from local memory",
    "٨. مصنع المهارات": "8. Skill builder",
    "اسم المهارة الجديدة": "New skill name",
    "وصف ما تفعله": "Describe what it does",
    "تعذر إنشاء المهارة": "Could not create skill",
    "إنشاء حزمة مهارة آمنة": "Create a safe skill package",
    # Group 9 — local cores
    "فعّل المجموعة التاسعة من مركز المهارات أولًا.": "Enable Group 9 from the Skills Center first.",
    "المجموعة التاسعة: الأنوية المحلية — 10 ميزات": "Group 9: Local cores — 10 features",
    "تشغيل كل ميزات المجموعة التاسعة": "Enable all Group 9 features",
    "التفكير متعدد الطبقات": "Multi-layered reasoning",
    "تحسين البحث": "Improve search",
    "خطة": "Plan",
    "تنفيذ": "Execute",
    "مراجعة": "Review",
    "الخطة: فهرس ثم استعلام": "Plan: index, then query",
    "تم الفهرسة": "Indexed",
    "فهرس محدَّث": "Index updated",
    "المراجعة سليمة": "Review passed",
    "أنجز مهمة تفكير بطبقاتها الثلاث وافتح البوابة": "Complete a three-layer reasoning task and open the gate",
    "الوعي المعرفي الذاتي": "Metacognitive awareness",
    "اختبارات ناجحة": "Tests passed",
    "الشبكات": "Networks",
    "أعلن معرفة مؤكدة وأخرى بلا دليل وشاهد التخفيض الصادق": "Declare one supported fact and one unsupported claim, then observe the honest confidence reduction",
    "فهم السياق الخفي": "Hidden context understanding",
    "افتح المتصفح": "Open browser",
    "ودّي يبقى سريع": "I want it to stay fast",
    "حلّل جملتين: بلا سياق ومع سياق سابق": "Analyze two sentences: one without context and one with prior context",
    "مولّد الفرضيات واختبارها": "Hypothesis generator and tester",
    "عندما يزيد التخزين المؤقت تنخفض مدة التحميل": "When caching increases, loading time decreases",
    "زيادة التخزين المؤقت": "Increase caching",
    "انخفاض مدة التحميل": "Reduce loading time",
    "ولّد فرضيات واختبر أولها واعرض التقرير": "Generate hypotheses, test the first one and show the report",
    "كاشف الفجوات المعرفية": "Knowledge gap detector",
    "إزاي أصلّح الصوت؟": "How do I fix the audio?",
    "دليل الإعداد المحلي": "Local setup guide",
    "سجّل سؤالًا بلا إجابة ثم اربطه بمصدر واعرض الفجوات": "Record an unanswered question, link it to a source and show the gaps",
    "استخراج المعرفة من الخبرات والملفات": "Extract knowledge from experiences and files",
    "لونا مساعدة محلية تدعم البحث والذاكرة والمهام": "LUNA is a local assistant for search, memory and tasks",
    "فهرس ملفًا محليًا وابحث فيه بلا شبكة": "Index a local file and search it offline",
    "مختبر قياس الذكاء والأداء": "Intelligence and performance benchmark lab",
    "شغّل بطارية القياس الحتمية الخمسة": "Run the five deterministic benchmarks",
    "مختبر المحاكاة طويلة المدى": "Long-horizon simulation lab",
    "رحلة الإعداد": "Setup journey",
    "تحضير": "Preparation",
    "تحقق": "Verification",
    "قائمة تحضير": "Preparation checklist",
    "ابدأ مهمة طويلة واعبر نقطة تحقق واعرض التقرير": "Start a long task, pass a checkpoint and show the report",
    "تقييم الذكاء والمهارات": "Intelligence and skills evaluation",
    "كتابة": "Writing",
    "قارن المهارات المزعومة بالمُثبتة واعرض المعايرة": "Compare claimed skills with verified skills and show calibration",
    "نواة تنفيذ المهام": "Task execution core",
    "قدّم مهمة من خطوتين وأنجزها واعرض الحالة": "Submit a two-step task, complete it and show its status",
    # Group 10 — labs and plans
    "فعّل المجموعة العاشرة من مركز المهارات أولًا.": "Enable Group 10 from the Skills Center first.",
    "المجموعة العاشرة: المختبرات والخطط — 16 ميزة": "Group 10: Labs and plans — 16 features",
    "تشغيل كل ميزات المجموعة العاشرة": "Enable all Group 10 features",
    "منشئ الأتمتة المرئي": "Visual automation builder",
    "تنظيف يومي": "Daily cleanup",
    "ابنِ تدفّقًا من ثلاث عقد وصدّر الخطة": "Build a three-node workflow and export the plan",
    "تسجيل جلسات التحكم وإعادة تشغيلها": "Record and replay control sessions",
    "فتح برنامج": "Open application",
    "أيقونة": "Icon",
    "تحميل": "Load",
    "اسم": "Name",
    "سجّل جلسة من ثلاثة إجراءات وخطّط لإعادة تشغيلها بسرعة مضاعفة": "Record a session with three actions and plan a replay at double speed",
    "التحكم الميكانيكي بالنوافذ": "Window management",

    "علن شاشة وخطّط تحريك نافذة داخل حدودها": "Capture the screen and plan moving a window within its bounds",
    "الوعي بتعدد الشاشات": "Multi-monitor awareness",
    "الجانبية": "Side panel",
    "سجّل شاشتين ووزّع نافذة واعرض التخطيط": "Register two screens, place a window and show the layout",
    "مولّد الواجهات التفاعلية الفورية": "Instant interactive UI generator",
    "استبيان سريع": "Quick survey",
    "اللغة": "Language",
    "عربي": "Arabic",
    "إنجليزي": "English",
    "التقييم": "Rating",
    "ولّد واجهة من ثلاثة عناصر واعرض معاينتها": "Generate a three-element interface and preview it",
    "العمل الجماعي المحلي": "Local collaboration",
    "لابتوب": "Laptop",
    "مكتبي": "Desktop",
    "سجّل جهازين وغيّر ملفات واعرض خطة المزامنة": "Register two devices, change files and show the sync plan",
    "دمج الحواس": "Sensor fusion",
    "مايك": "Microphone",
    "كاميرا": "Camera",
    "ادمج قراءتين موزونتين من حاسّتين": "Fuse weighted readings from two sensors",
    "استوديو الصوت الذكي": "Smart audio studio",
    "بودكاست": "Podcast",
    "موسيقى": "Music",
    "أنشئ مشروعًا صوتيًا بمسارين واعرض خطة المونتاج": "Create an audio project with two tracks and show the editing plan",
    "مختبر جودة النطق": "Speech quality lab",
    "لونا مساعدة ذكية": "LUNA is an intelligent assistant",
    "لونا مساعدة ذكيا": "LUNA is an intelligent assistant",
    "قِس جودة نطق نصيًا بمعدل الأخطاء الكلمة والحرف": "Measure text-to-speech quality using word and character error rates",
    "الإخراج الصوتي السينمائي": "Cinematic audio output",
    "جملة أولى هنا. وجملة ثانية أطول قليلًا!": "First sentence here. A second sentence that is a little longer!",
    "خطّط توقيت سرد صوتي من جملتين": "Plan voice narration timing for two sentences",
    "مختبر المؤثرات الصوتية": "Sound effects lab",
    "صوت هادئ": "Calm voice",
    "صمّم سلسلة مؤثرات متحقّقة من المدى واعرض التقرير": "Design a range-checked effects chain and show the report",
    "مختبر التحقيق الرقمي": "Digital forensics lab",
    "استورد أحداثًا واعرض الانفجارات الزمنية المشبوهة": "Import events and show suspicious time clusters",
    "مدير الحياة الرقمية على الكمبيوتر": "Desktop digital life manager",
    "سجّل عناصر رقمية واعرض خطة تنظيف بموافقة بشرية": "Register digital items and show a cleanup plan requiring human approval",
    "مدير محفظة المشاريع": "Project portfolio manager",
    "تقرير شهري": "Monthly report",
    "تسليم تقرير ديسمبر": "December report delivery",
    "جمع البيانات": "Collect data",
    "مراجعة لغوية": "Language review",
    "أنشئ مشروعًا بمهمتين وأنجز واحدة واعرض التقدم": "Create a project with two tasks, complete one and show progress",
    "مختبر تطوير إضافات LOKY": "LOKY extension development lab",
    "تحقّق من بيان إضافة وولّد هيكلها وخطة تحميل آمنة": "Validate an extension manifest and generate its scaffold and a safe loading plan",
    "العمل": "Work",
    "لونا": "LUNA",
    "جاهزة للبدء": "Ready to start",
    "أنشئ مساحة عمل وابعت ملاحظة واعرض الملخص": "Create a workspace, send a note and show the summary",
    # Additional connected capabilities
    "القدرات الإضافية متوقفة": "Additional capabilities are disabled",
    "فعّل القدرات الإضافية من مركز المهارات أولًا.": "Enable additional capabilities from the Skills Center first.",
    "القدرات الإضافية: عقل لونا الموصول — 12 خدمة": "Additional capabilities: Connected LUNA mind — 12 services",
    "تشغيل كل القدرات الإضافية": "Enable all additional capabilities",
    "تفعيل هذه القدرة": "Enable this capability",
    "تعذّر تنفيذ القدرة": "Could not execute capability",
    "مقياس الثقة في الإجابات": "Answer confidence meter",
    "ذاكرة محلية": "Local memory",
    "المستخدم يفضّل الردود المختصرة ليلًا": "The user prefers concise replies at night",
    "سجل محادثات ليلي": "Night conversation log",
    "رد مطوّل مرّة واحدة": "One long reply",
    "قيّم ادّعاءً من دليلين متضادّين بعد تسجيل مصدر موثوق": "Evaluate a claim using two conflicting pieces of evidence after recording a trusted source",
    "تعلّم التصحيحات التلقائي": "Automatic correction learning",
    "افتح الملف": "Open file",
    "افتح الملف المطلوب": "Open the requested file",
    "علّم لونا تصحيحًا ثم جرّب الدور الحواري الذي يطبّقه ويخطّط الرد": "Teach LUNA a correction, then test the conversational turn that applies it and plans a response",
    "سجل القرارات ونتائجها": "Decision and outcome log",
    "ترقية إصدار تجريبي": "Promote a test release",
    "بعد نجاح الاختبارات": "After tests pass",
    "استقرار المحرّك": "Engine stability",
    "التأجيل": "Deferral",
    "تحسّن الأداء": "Performance improved",
    "ثبّت الأداء": "Lock in performance",
    "سجّل قرارًا وأغلق حلقتها بنتيجة موثّقة واعرض الإحصاء": "Record a decision, close its loop with a documented outcome and show the statistics",
    "إدارة الحوار حسب الموقف": "Situation-aware dialogue management",
    "خطّط ردّين لموقفين (ليل مشغول، استعجال) واعرض السجل": "Plan two responses for two situations (busy night, urgency) and show the log",
    "فروع التجارب وترويجها": "Experiment branches and promotion",
    "تجربة-أ": "Experiment-A",
    "خط أساس": "Baseline",
    "تجربة-ب": "Experiment-B",
    "تحسين مقترح": "Proposed improvement",
    "نجحت": "Passed",
    "أنشئ شجرة تجارب وروّج الجذر واعرض الإحصاء": "Create an experiment tree, promote the root and show statistics",
    "ذاكرة علاقات الملفات": "File relationship memory",
    "سجّل فتح ملفات متتابعة واسأل عن ما يرتبط باسم ملف": "Record sequential file openings and ask what is related to a filename",
    "كشف الاعتماديات الخفية": "Hidden dependency detection",
    "راجع سجل اعتماديات معلَن واكتشف الخفي والحلقات": "Review a declared dependency log and find hidden dependencies and cycles",
    "مركز الإشعارات وساعات الهدوء": "Notifications and quiet hours center",
    "تنبيه أول": "First alert",
    "جسم أول": "First body",
    "تنبيه-الذاكرة": "Memory-alert",
    "تنبيه ثانٍ": "Second alert",
    "جسم ثانٍ": "Second body",
    "تقرير جاهز": "Report ready",
    "التفاصيل داخل": "Details inside",
    "ادفع ثلاثة إشعارات (اثنان متراكمان) وجرّب التسليم ليلًا ثم صباحًا": "Queue three notifications (two stacked) and test delivery at night and then in the morning",
    "الحلول المتوازية المنسّقة": "Coordinated parallel solutions",
    "رتّب مجلد التنزيلات": "Organize the Downloads folder",
    "شغّل دورة توليد وتنفيذ وتقييم محقونة واعرض الفائز وجدول المقارنة": "Run an injected generation, execution and evaluation cycle, then show the winner and comparison table",
    "مدير الإصدارات وبوابة الجاهزية": "Release manager and readiness gate",
    "إصلاحات الجولة": "Round fixes",
    "إصلاح تنفّس الأفاتار": "Fix avatar breathing",
    "ربط القدرات الإضافية": "Connect additional capabilities",
    "أضف سجل تغييرات واقطع إصدارًا عبر بوابة الجاهزية الكاملة": "Add a changelog and cut a release through the full readiness gate",
    "تقييم مهارات لونا": "Evaluate LUNA skills",
    "اجتياز اختبارات الذاكرة": "Pass memory tests",
    "مواصفة الأتمتة مغطاة": "Automation specification covered",
    "أضف دليلَي اختبار ومواصفة واعرض تقرير الفجوات والقوة": "Add two test evidences and a specification, then show the gap and strength report",
    "الإدراك الزمني لتوقيت الخطوات": "Temporal awareness of step timing",
    "جمع": "Collect",
    "لاحظ نمط سير عمل ثلاث مرات وتوقّع الخطوة التالية والزمن المتبقي": "Observe a workflow pattern three times and predict the next step and remaining time",
    # Group 11 — devices and perception
    "فعّل المجموعة الحادية عشرة من مركز المهارات أولًا.": "Enable Group 11 from the Skills Center first.",
    "المجموعة الحادية عشرة: الأجهزة والإدراك — 6 ميزات": "Group 11: Devices and perception — 6 features",
    "تشغيل كل ميزات المجموعة الحادية عشرة": "Enable all Group 11 features",
    "وضع القيادة الصوتية الكامل": "Full voice control mode",
    "لونا افتح المتصفح": "LUNA, open the browser",
    "اضبط كلمة الاستيقاظ، قطّع طاقة مايك عيّنة، وطابق أمرًا صوتيًا واعرض التقرير": "Set the wake word, segment a sample microphone signal, match a voice command and show the report",
    "فهم الأخطاء من الصور": "Understand errors from images",
    "حلّل نص شاشة فيه تتبع بايثون ورمز نظام ورسالة وصول واعرض التقرير": "Analyze a screen containing a Python traceback, system code and access message, then show the report",
    "مدير الأجهزة الطرفية": "Peripheral device manager",
    "مايك USB": "USB microphone",
    "استوديو": "Studio",
    "سجّل جهازًا، صِله، تفاوض على القدرات (طباعة ستُرفض)، واعرض الحالة": "Register and connect a device, negotiate capabilities (printing will be denied) and show status",
    "الإدراك المكاني المتقدم": "Advanced spatial perception",
    "عرّف غرفة، أدخل قراءات مسافة من حسّاس، وافحص مسارًا وأفضل اتجاه خالٍ": "Define a room, enter sensor distance readings and inspect a route and the best clear direction",
    "التفاعل الطبيعي بالإشارات والصوت": "Natural gesture and voice interaction",
    "افتح ده": "Open this",
    "الحالة كويسة": "Status is good",
    "ادمج إشارة كاميرا مع جملة مايك في نية واحدة واعرض سجل الدمج": "Fuse a camera gesture with a microphone phrase into one intent and show the fusion log",
    "مختبر الإلكترونيات والدوائر": "Electronics and circuits lab",
    "احسب قانون أوم، توازي مقاومتين، مقاومة ليد، مقسّم جهد، وتردد مؤقت 555": "Calculate Ohm's law, two parallel resistors, an LED resistor, a voltage divider and a 555 timer frequency",
    # Group 12 — files, time and diagnostics
    "فعّل المجموعة الثانية عشرة من مركز المهارات أولًا.": "Enable Group 12 from the Skills Center first.",
    "المجموعة الثانية عشرة: الملفات والوقت والتشخيص — 4 ميزات": "Group 12: Files, time and diagnostics — 4 features",
    "تشغيل كل ميزات المجموعة الثانية عشرة": "Enable all Group 12 features",
    "التراجع واستعادة الملفات": "File rollback and restore",
    "النسخة الجديدة": "New version",
    "النسخة القديمة": "Previous version",
    "محتوى محذوف": "Deleted content",
    "سجّل كتابة وحذف ونقل ثم تراجع خطوة واعرض الدفتر": "Record a write, delete and move, then roll back one step and show the journal",
    "إصلاح عاجل": "Urgent fix",
    "كتابة تقرير": "Write a report",
    "مراجعة بريد": "Review email",
    "أضف مهام بأولويات ومواعيد ثم خطّط يومًا بكتل تركيز واستراحات": "Add tasks with priorities and deadlines, then plan a day with focus blocks and breaks",
    "بطء": "Slowdown",
    "سخونة": "Overheating",
    "ضغط_المعالج": "CPU_load",
    "شخّص من أعراض الجهاز ورتّب الأسباب الأقرب مع فحص مقترح لكل سبب": "Diagnose device symptoms, rank the most likely causes and suggest a test for each",
    "حرارة_المعالج": "CPU_temperature",
    "سجّل قراءات مؤشر من جهازك وشاهد الاتجاه والمستوى والدقائق حتى حد التحذير": "Record a metric from your device and view its trend, level and minutes until the warning threshold",
    # Group 13 — archive, rights and evidence
    "فعّل المجموعة الثالثة عشرة من مركز المهارات أولًا.": "Enable Group 13 from the Skills Center first.",
    "المجموعة الثالثة عشرة: الأرشيف والحقوق والأدلة — 6 ميزات": "Group 13: Archive, rights and evidence — 6 features",
    "تشغيل كل ميزات المجموعة الثالثة عشرة": "Enable all Group 13 features",
    "إدارة الحقوق والمصادر": "Rights and sources management",
    "ويكي-مرجع": "Wiki-reference",
    "ويكي المرجع": "Reference wiki",
    "خاص-1": "Private-1",
    "ملاحظات شخصية": "Personal notes",
    "سجّل مصدرًا مرخّصًا وآخر خاصًا ثم اختبر الاستخدام المسموح وراجع تقرير الحقوق": "Register a licensed source and a private one, test permitted use and review the rights report",
    "إثبات إنجاز المهام بالأدلة": "Prove task completion with evidence",
    "مهمة-عرض": "Demo-task",
    "عرض توضيحي للإثبات": "Evidence demonstration",
    "تم تجهيز الملفات": "Files prepared",
    "محتوى الدليل الأول": "First evidence content",
    "تم التنفيذ والتحقق": "Executed and verified",
    "محتوى الدليل الثاني": "Second evidence content",
    "سجّل مهمة بمعايير إنجاز وأرفق أدلة ببصمة SHA-256 ثم أعلن الإنجاز وشاهد التقرير": "Record a task with completion criteria, attach SHA-256 evidence, then declare completion and view the report",
    "الاستقلالية التدريجية": "Gradual autonomy",
    "اجرأ فعلًا منخفض الخطورة وسجّل نتائجه الناجحة وشاهد كيف ترتفع درجة الاستقلالية تدريجيًا": "Perform a low-risk action, record its successful outcomes and observe how autonomy increases gradually",
    "ح-1": "E-1",
    "جهاز": "Device",
    "تنظيف بدء التشغيل": "Startup cleanup",
    "تحسّن ملحوظ": "Noticeable improvement",
    "ح-2": "E-2",
    "ح-3": "E-3",
    "تحديث التعريفات": "Update drivers",
    "بلا تحسّن": "No improvement",
    "أضف حالات خبرة متشابهة ثم اطلب اقتراحًا لسياق مماثل وشاهد الثقة وعدد الأدلة": "Add similar experience cases, request a suggestion for a related context and view confidence and evidence count",
    "شغّل قياسًا تجريبيًا محليًا لقدرات لونا ثم احفظ خط أساس وقارن نتائج جديدة به": "Run a local benchmark of LUNA capabilities, save a baseline and compare new results with it",
    "المتصفح": "Browser",
    "عرض": "View",
    "أدوات المجموعة الثانية مضافة فوق المجموعة الأولى دون استبدالها. لكل ميزة مفتاح تشغيل مستقل. بعض الوظائف تعمل محليًا، وبعضها يوضح المتطلبات غير المتاحة بدل ادعاء تنفيذها.": "Group 2 tools extend Group 1 without replacing it. Each feature has its own switch. Some functions run locally; others explain unavailable requirements rather than claiming to execute.",
    "المجموعة الثالثة مضافة فوق المجموعتين السابقتين. كل ميزة لها مفتاح مستقل. الإجراءات التي تغيّر الملفات تعرض معاينة أو تحتاج تأكيدًا، والإضافات لا تشغّل كودًا خارجيًا.": "Group 3 extends the previous two groups. Every feature has its own switch. File-changing actions show a preview or require confirmation, and extensions do not run external code.",
    # Composer menu and message chrome
    "إرفاق ملفات": "Attach files",
    "اختيار ملفات من الجهاز": "Choose files from this device",

    "إرفاق صور للمحادثة": "Attach images to chat",
    "إدراج أمر توليد صورة في مربع الكتابة": "Insert an image-generation prompt into the composer",
    "ويب": "Web",
    "فريق": "Team",
    "بدون ذاكرة": "Memory off",
    # Study center — tutor, planning and learning explanations
    "— الجاهزية: لا تقييم بعد (اعمل امتحان تشخيصي)": "— Readiness: not assessed yet (take a diagnostic exam)",
    "وسلسلة تثبيتك صفر — جرّب درس علاجي للموضوع ده.": "Your mastery streak is zero — try a remedial lesson for this topic.",
    "مفيش أخطاء متكررة مسجلة — كمّل مذاكرة عادي.": "No recurring mistakes are recorded — keep studying as usual.",
    "لربط متطلب سابق اكتب: اربط: الموضوع الأول قبل الموضوع الثاني.": "To link a prerequisite, type: link: topic one before topic two.",
    "مفيش جلسة معلّم مفتوحة. اكتب مسألتك في الخانة واضغط «ابدأ الجلسة» — ": "No tutor session is open. Enter your problem and press “Start session” — ",
    "المعلّم بشرح خطوة واحدة في كل مرة، والإجابة النهائية مش بتتقال قبل محاولتك.": "The tutor explains one step at a time and will not reveal the final answer before you try.",
    "الإجابات المستقلة بس هي اللي تتحسب في ملف تعلمك؛ الكشف الصريح لا يُحتسب إتقانًا.": "Only independent answers count toward your learning profile; revealing the solution does not count as mastery.",
    "صفحة المعلّم الذكي: مسألة → جلسة تفاعلية خطوة بخطوة داخل محادثة LOKY.": "AI tutor page: problem → an interactive step-by-step session inside the LOKY conversation.",
    "#المعلّم الذكي": "#AI Tutor",
    "مسألة جديدة (المعلّم يشرح خطوة واحدة في كل مرة):": "New problem (the tutor explains one step at a time):",
    "مثل: جسم كتلته 3 كجم يتسارع 4 م/ث². ما القوة؟": "For example: an object with a mass of 3 kg accelerates at 4 m/s². What is the force?",






    "الجلسة بتتكمل في محادثة LOKY، ولو قفلت التطبيق ترجع تلاقي الجلسة محفوظة.": "The session continues in the LOKY conversation. If you close the app, you can return to the saved session.",
    "يفتح نافذة مركز الدراسة فوق بيانات study_data المحلية الحالية.": "Opens the Study Center window using the current local study_data.",













    "اعمل اختبار تشخيصي": "Create a diagnostic test",

    "اعمل امتحان سريع 5 سؤال": "Create a 5-question quick exam",


    "حدّث خطتي": "Update my plan",


    "دربني على أخطائي": "Train me on my mistakes",

    "اعمل درس علاجي": "Create a remedial lesson",



    "تقييم المستوايا": "Evaluate my level",



    # Archive center and smart archive — local-only privacy and data lifecycle














    "لن يُنسخ أي محتوى أو يُرفع إلى الإنترنت. أرشفة {len(paths)} ملفًا؟": "No file contents will be copied or uploaded. Index {len(paths)} file(s)?",




































    "تمت فهرسة البيانات الوصفية، لكن لم يُستخرج نص صالح.": "File metadata was indexed, but no valid text was extracted.",
    "لم أتمكن من استخراج نص": "Could not extract text",
    "لم يتم العثور على نص": "No text was found",



    "لا يوجد نص محفوظ أو أن حماية هذا الحساب غير متاحة.": "No text is saved, or protection is unavailable for this account.",






    # Semantic memory



    "المحرك الخارجي يدعم البحث، لكن لا يوفّر سردًا شاملًا أو حذفًا دقيقًا من هذه الواجهة.": "The external engine supports search, but it does not expose full listing or precise deletion from this interface.",
    "المحرك الحالي لا يوفّر عرضًا شاملًا. اكتب عبارة بحث لاسترجاع النتائج المتاحة.": "The current engine does not support full listing. Enter a search phrase to retrieve available results.",
    # Integrations center and focus settings

    "حالة فعلية لتكاملات VEIO ومشروعات المقارنة. «مكيّف» يعني أن VEIO تستخدم تنفيذها الخاص، ": "Actual status of VEIO integrations and comparison projects. “Adapted” means VEIO uses its own implementation, ",
    "وليس تشغيل إطار المصدر الأصلي. المراجع المحفوظة لا تُحسب كميزات فعالة.": "not the original source framework. Saved references do not count as active features.",















    "وضع الخصوصية الخاص يمنع اختبار اتصالات GitHub وGoogle Calendar وMCP.": "Private mode blocks tests of GitHub, Google Calendar and MCP connections.",

    "UI Automation محلي للتحكم في النوافذ وعناصرها. ": "Local UI Automation for controlling windows and their elements. ",
    "لا يتم تشغيل أوامر نظام حرة من هذه الصفحة.": "This page does not run arbitrary system commands.",
    "فحص النوافذ المفتوحة": "Inspect open windows",
    "إدارة مهارة فهم الشاشة": "Manage the screen-understanding skill",
    "تظهر هنا أسماء النوافذ المرئية بعد طلب الفحص.": "Visible window names appear here after you request an inspection.",
    "الفحص غير متاح. راجع الموافقة المحلية والمهارة ووضع الخصوصية.": "Inspection is unavailable. Review local consent, the skill and privacy mode.",
    "وضع التركيز يكتم إشعارات VEIO أثناء جلسة محددة ويؤجل المبادرات. ": "Focus mode silences VEIO notifications during a timed session and defers proactive prompts. ",
    "لا يغيّر إعدادات Windows دون اختيارك.": "It does not change Windows settings without your choice.",
    "مدة الجلسة": "Session duration",
    "السماح بالتذكيرات الصريحة أثناء التركيز": "Allow explicit reminders during focus",
    "ابدأ التركيز": "Start focus",
    "أوقف التركيز": "Stop focus",
    "افتح إعدادات Focus Assist في Windows": "Open Focus Assist settings in Windows",
    "التركيز داخل VEIO يكتم إشعارات التطبيق فقط. فتح Focus Assist يوصلك لإعدادات Windows؛ ": "VEIO focus mode only silences app notifications. Opening Focus Assist takes you to Windows settings; ",
    "اختيار Priority only أو Alarms only أو إيقافه يظل بيدك.": "choosing Priority only, Alarms only or turning it off remains your choice.",
    "الكود سيعمل داخل WebAssembly بمهلة 5 ثوانٍ وحد ذاكرة 128 MiB. ": "The code runs inside WebAssembly with a 5-second timeout and a 128 MiB memory limit. ",
    "الموافقة لمرة واحدة لهذا الكود والمدخلات فقط. أي تعديل يتطلب موافقة جديدة.": "Approval applies once to this code and these inputs only. Any change requires new approval.",
    "موافقة تشغيل إضافة غير موثوقة": "Approve execution of an untrusted extension",
    # Shared dialogs and status messages
    "تأكيد": "Confirm",
    "موافق": "OK",
    "حفظ": "Save",
    "تحديث": "Refresh",
    "حذف": "Delete",

    "إعادة المحاولة": "Retry",
    "غير متصل": "Not connected",
    "غير معروف": "Unknown",
    "تم الحفظ": "Saved",
    "تعذر حفظ المفتاح": "Could not save the key",

}

_ACTIVE_LANGUAGE = "ar"


def active_language() -> str:
    """Return the language most recently selected for this VEIO process."""
    return _ACTIVE_LANGUAGE


_EN_TO_AR = {}
for _arabic, _english in _AR_TO_EN.items():
    _EN_TO_AR.setdefault(_english, _arabic)


_DYNAMIC_PREFIX_TRANSLATIONS = (
    ("فتح المشروع ", "Open project "),
    ("تعذّر التحقق من الصلاحية: ", "Could not verify permission: "),
    ("تعذّرت قراءة المشاريع: ", "Could not read projects: "),
    ("تعذّر فتح المشروع: ", "Could not open project: "),
    ("إنشاء مشروع محلي باسم ", "Create a local project named "),
    ("حفظ تعديلات المشروع ", "Save changes to project "),
    ("إضافة رابط إلى المشروع ", "Add a link to project "),
    ("حذف المشروع ", "Delete project "),
    ("تم حذف المشروع لكن تعذر تحديث المحادثات المرتبطة: ", "Project was deleted, but linked conversations could not be updated: "),
    ("تعذر تحديث الأرشيف: ", "Could not refresh archive: "),
    ("تعذر حفظ سياسة الاحتفاظ: ", "Could not save retention policy: "),
    ("تعذر قراءة الإحصاءات: ", "Could not read statistics: "),
    ("تعذر قراءة الأرشيف: ", "Could not read archive: "),
    ("تعذر قراءة سياسة الاحتفاظ: ", "Could not read retention policy: "),
    ("تعذر قراءة الذاكرة الدلالية: ", "Could not read semantic memory: "),
    ("تعذر التحقق من جاهزية Windows UIA: ", "Could not verify Windows UIA readiness: "),
    ("تعذر فحص النوافذ: ", "Could not inspect windows: "),
    ("تعذر قراءة حالة التركيز: ", "Could not read focus status: "),
    ("تعذر بدء التركيز: ", "Could not start focus: "),
    ("تعذر إيقاف التركيز: ", "Could not stop focus: "),
    ("تعذر فتح إعدادات Windows: ", "Could not open Windows settings: "),
    ("تمت فهرسة البيانات الوصفية؛ تعذر استخراج النص: ", "Metadata was indexed; text extraction failed: "),
    ("تمت فهرسة البيانات الوصفية، ولم يُحفظ النص: ", "Metadata was indexed; text was not saved: "),
    ("تمت فهرسة البيانات الوصفية فقط؛ تعذر استخراج النص: ", "Only metadata was indexed; text extraction failed: "),
    ("تمت فهرسة ", "Indexed "),
    ("تعذر قراءة ", "Could not read "),
    ("تعذر ربط ", "Could not connect "),
    ("تعذر فصل ", "Could not disconnect "),
    ("تعذر إعداد ", "Could not configure "),
    ("تعذر حفظ ", "Could not save "),
    ("تعذر حذف ", "Could not delete "),
    ("تم نشر المهارة: ", "Skill published: "),
    ("تعذر تصدير ", "Could not export "),
    ("تم إنشاء الحزمة: ", "Package created: "),
    ("تعذر التصدير: ", "Export failed: "),
    ("تعذر التحديث: ", "Update failed: "),
    ("سلسلة الاستمرار: ", "Study streak: "),
    ("دقائق المذاكرة النهاردة: ", "Study minutes today: "),
    ("بطاقات مستحقة الآن: ", "Flashcards due now: "),
    ("بطاقة: ", "Flashcard: "),
    ("مهمة ", "Task "),
    ("بطاقات مستحقة: ", "Flashcards due: "),
    ("امتحان ", "Exam "),
    ("نصيحة: ", "Tip: "),
    ("ترتيب المراجعة المقترح حسب المتطلبات السابقة:", "Suggested review order based on prerequisites:"),
    ("إجابتك في الخطوة الحالية:", "Your answer for the current step:"),
    ("إجابة المعلّم: ", "Tutor answer: "),
    ("درّسني: ", "Teach me: "),
    ("فشل الإجراء: ", "Action failed: "),
    ("تعذر تحديث قائمة المهارات: ", "Could not refresh the skills list: "),
)
_DYNAMIC_SUFFIX_TRANSLATIONS = (
    (" — اضغط للإزالة", " — click to remove"),
    (" نهائيًا ومرفقاته", " permanently with its attachments"),
    (" · الملف غير موجود", " · file not found"),
    (" · لم تُمس الملفات الأصلية.", " · original files were not touched."),
)


def translate_text(value: object, language: str = "ar") -> str:
    """Translate known UI copy without rewriting user data embedded in status text."""
    text = str(value or "")
    use_english = str(language).lower() in {"en", "english"}
    exact = _AR_TO_EN if use_english else _EN_TO_AR
    if text in exact:
        return exact[text]

    translated = text
    for arabic, english in _DYNAMIC_PREFIX_TRANSLATIONS:
        source, target = (arabic, english) if use_english else (english, arabic)
        if translated.startswith(source):
            translated = target + translated[len(source):]
            break
    for arabic, english in _DYNAMIC_SUFFIX_TRANSLATIONS:
        source, target = (arabic, english) if use_english else (english, arabic)
        if translated.endswith(source):
            translated = translated[:-len(source)] + target
            break
    return translated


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
        try:
            if bool(obj.property("veioI18nSkip")):
                return
            skip_text = bool(obj.property("veioI18nSkipText"))
        except (AttributeError, RuntimeError):
            skip_text = False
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
        if isinstance(obj, (QAbstractButton, QLabel, QGroupBox)) and not skip_text:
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
        global _ACTIVE_LANGUAGE
        normalized = "en" if str(language).lower() in {"en", "english"} else "ar"
        self.language = normalized
        _ACTIVE_LANGUAGE = normalized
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


__all__ = ["InterfaceLanguageManager", "active_language", "translate_text"]
