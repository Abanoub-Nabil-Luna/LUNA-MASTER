"""Local, deterministic UI translations for VEIO desktop widgets.

The source text remains Arabic in the codebase. This module translates only known
interface strings; it never translates user messages, project names, model names,
file names, or arbitrary content returned by providers.
"""
from __future__ import annotations

import re
from typing import Callable


EN_TRANSLATIONS: dict[str, str] = {
    # Window, top bar, navigation and menus
    "VEIO — مساعدك الذكي": "VEIO — Your AI Assistant",
    "إظهار / إخفاء سجل المحادثات": "Show / hide conversation history",
    "اختيار نموذج الذكاء الاصطناعي": "Choose an AI model",
    "محادثة جديدة": "New chat",
    "مشاركة المحادثة — نسخ النص": "Share conversation — copy text",
    "مشاركة المحادثة": "Share conversation",
    "الإضافات والتكاملات": "Extensions & integrations",
    "الإعدادات": "Settings",
    "ابحث أو اسأل LUNA…  (Enter)": "Search or ask LUNA… (Enter)",
    "يبحث في محادثاتك الحقيقية — Enter ينقل إلى خانة بحث المحادثة": "Searches your conversations — press Enter to open chat search",
    "لوحة الأوامر السريعة (Ctrl+K)": "Quick command palette (Ctrl+K)",
    "المحادثة": "Chat",
    "المحادثة وسجلها": "Chat and history",
    "الوكلاء": "Agents",
    "الوكلاء وتنفيذ المهام": "Agents and task execution",
    "الذاكرة": "Memory",
    "الذاكرة وإدارتها": "Memory and management",
    "الدراسة": "Study",
    "مركز الدراسة والتعلم": "Study and learning center",
    "الصوت": "Voice",
    "الصوت والمحادثة الصوتية": "Voice and voice chat",
    "الملفات": "Files",
    "الملفات والمرفقات": "Files and attachments",
    "اقتراحات وتحسينات VEIO": "VEIO suggestions and improvements",
    "حساب: {_account_name} — الإعدادات": "Account: {_account_name} — Settings",
    "تبديل اتجاه الواجهة بين العربية والإنجليزية": "Switch the interface language between Arabic and English",
    "المزيد": "More",
    "صفحات إضافية": "More pages",
    "⏸ إيقاف التعلم": "⏸ Pause learning",
    "▶ تشغيل التعلم": "▶ Resume learning",
    "⛔ إيقاف طوارئ": "⛔ Emergency stop",
    "إيقاف الإجراءات الخارجية والتعلم والصوت مؤقتًا": "Temporarily stop external actions, learning, and voice",
    "مركز التطوير الذاتي": "Self-improvement center",
    "المهارات  ◫": "Skills  ◫",
    "الأساسيات  ①": "Core  ①",
    "إدارة ميزات VEIO وحالتها": "Manage VEIO features and their status",
    "القائمة الرئيسية والخيارات": "Main menu and options",
    "＋ محادثة جديدة": "＋ New chat",
    "المهارات والميزات": "Skills and features",
    "أوامر الميزات": "Feature commands",
    "التكاملات (GitHub / MCP)": "Integrations (GitHub / MCP)",
    "مركز الإضافات / المتجر": "Extensions center / store",
    "إدارة VEIO والإعدادات": "VEIO management and settings",
    "وضع الخصوصية": "Privacy mode",
    "عادي — استخدام الخدمات المتاحة": "Normal — use available services",
    "متوازن — تقليل حفظ التفاصيل": "Balanced — save fewer details",
    "خاص — منع الاتصالات السحابية": "Private — block cloud connections",
    "إعدادات الصوت": "Voice settings",
    "الرد بالصوت": "Voice replies",
    "اختيار صوت LUNA — VoiceTuT المصري": "Choose LUNA's voice — Egyptian VoiceTuT",
    "⏹ إيقاف الصوت": "⏹ Stop audio",
    "🎧 الاستماع المستمر": "🎧 Continuous listening",
    "🟢 كلمة التنشيط: «LUNA»": "🟢 Wake word: “LUNA”",
    "إظهار LUNA العائمة فوق سطح المكتب": "Show the floating LUNA companion",
    "المظهر": "Appearance",
    "لون التمييز": "Accent color",
    "تصغير": "Minimize",
    "تكبير / استعادة": "Maximize / restore",
    "إخفاء VEIO وإظهار LUNA عائمة فوق سطح المكتب": "Hide VEIO and show the floating LUNA companion",
    "طي / توسيع القائمة الجانبية  (Ctrl+B)": "Collapse / expand the sidebar (Ctrl+B)",
    "طي / توسيع القائمة الجانبية": "Collapse / expand sidebar",
    "مفتاح مزوّد الذكاء مضبوط؛ الاتصال الفعلي يحتاج إنترنت.": "The AI provider key is configured; an active connection requires the internet.",
    "اضبط مفتاح مزوّد الذكاء في ملف .env لبدء المحادثة.": "Configure an AI provider key in the .env file to start chatting.",
    "القائمة والإعدادات": "Menu and settings",
    "مزوّد ونموذج المحادثة الحاليان": "Current chat provider and model",

    # Dashboard and first-run experience
    "صباح الخير": "Good morning",
    "مساء الخير": "Good evening",
    "بريفينج اليوم": "Today's briefing",
    "مساحة عملك الذكية جاهزة.": "Your intelligent workspace is ready.",
    "LISTEN FOR  “LUNA”  ·  جاهزة للاستماع": "LISTEN FOR “LUNA” · Ready to listen",
    "بدء الاستماع لكلمة «LUNA»": "Start listening for the “LUNA” wake word",
    "وضع التصفح المتخفي": "Incognito mode",
    "أوقف إرسال المحادثات والمرفقات إلى خدمات الذكاء الاصطناعي السحابية.": "Stop sending conversations and attachments to cloud AI services.",
    "تشغيل الوضع الخاص": "Enable private mode",
    "سياق النافذة النشطة": "Active window context",
    "يسمح بإضافة اسم النافذة النشطة إلى طلبك عند الاستعانة بـ LUNA؛ لا توجد مراقبة مستمرة للشاشة.": "Allows the active window title to be added to your request when using LUNA; the screen is not monitored continuously.",
    "السماح بسياق النافذة": "Allow window context",
    "اقتراحات VEIO": "VEIO suggestions",
    "راجع اقتراحات تحسين VEIO، واختر بنفسك ما تريد تطبيقه.": "Review VEIO improvement suggestions and choose what to apply.",
    "فتح الاقتراحات  ←": "Open suggestions  ←",
    "ابدأ محادثة": "Start a chat",
    "افتح محادثة جديدة مع LUNA فورًا.": "Open a new chat with LUNA.",
    "استكشف الوكلاء": "Explore agents",
    "مركز الوكيل وتنفيذ المهام.": "Agent and task execution center.",
    "اسأل LUNA عن دراستك": "Ask LUNA about your studies",
    "ابحثي في مصادرك أو تابعي كورساتك من المحادثة.": "Search your sources or continue your courses from the chat.",
    "ساعديني أتابع مذاكرتي من مصادري، أو افتحي منصة الدراسة إذا طلبت منك.": "Help me track my studying from my sources, or open the study platform when I ask.",
    "ابحثي في ملفاتي": "Search my files",
    "اطلبي من LUNA البحث داخل أسماء الملفات ومحتواها.": "Ask LUNA to search file names and contents.",
    "ابحثي في ملفاتي عن": "Search my files for",
    "VEIO  ·  YOUR PERSONAL AI DESKTOP  ·  الخصوصية تحت تحكمك": "VEIO · YOUR PERSONAL AI DESKTOP · YOUR PRIVACY, YOUR CONTROL",
    "إرفاق الملفات": "Attach files",
    "اسأل LUNA أي شيء…": "Ask LUNA anything…",
    "الإدخال الصوتي": "Voice input",
    "إرسال": "Send",
    "نظرة سريعة": "Quick overview",
    "النموذج النشط": "Active model",
    "حالة النظام": "System status",
    "الخطة": "Plan",
    "محلية بالكامل — بلا اشتراك": "Fully local — no subscription",
    "بريفينج الصباح": "Morning briefing",
    "ملخص مصادرك المحلية — بدون موديل": "Summary of your local sources — no model required",
    "إدارة النماذج": "Manage models",
    "زجاج مفعّل": "Glass enabled",
    "بدون زجاج": "Glass disabled",
    "المحادثات المحفوظة": "Saved conversations",

    # Chat, composer, history and sources
    "＋  محادثة جديدة": "＋  New chat",
    "🔍  بحث في المحادثات": "🔍  Search conversations",
    "المحادثات محفوظة على جهازك": "Conversations are stored on your device",
    "أنا LUNA، أقدر أساعدك في إيه؟": "I'm LUNA. How can I help?",
    "↓ أحدث رسالة": "↓ Latest message",
    "الانتقال إلى أحدث رسالة في المحادثة": "Jump to the latest message in the conversation",
    "يفكّر...": "Thinking...",
    "معاينة الرد الجاري — غير نهائية": "Live response preview — not final",
    "لا توجد ملفات مرفقة": "No files attached",
    "اكتب لـ LUNA أو الصق صورة...  (Enter إرسال • Shift+Enter سطر جديد • ↑ رسالتك السابقة)": "Message LUNA or paste an image… (Enter to send • Shift+Enter for a new line • ↑ previous message)",
    "إرفاق ملفات": "Attach files",
    "اختيار أداة دراسة ومذاكرة": "Choose a study tool",
    "التحدث إلى LUNA": "Talk to LUNA",
    "تشغيل أو إيقاف الاستماع المستمر": "Toggle continuous listening",
    "إضافة ملفات وصور وأدوات ورسالة بحث": "Add files, images, tools, or a search prompt",
    "إضافة": "Add",
    "إخفاء هامش المصادر": "Hide sources panel",
    "مصادر بحث الإنترنت الفعلية المستخدمة في هذه المحادثة فقط": "Actual web sources used in this conversation only",
    "← رجوع": "← Back",
    "مصادر": "Sources",
    "المرفقات": "Attachments",
    "المحادثات": "Conversations",
    "محادثة بدون عنوان": "Untitled conversation",
    "فتح المحادثة": "Open conversation",
    "✏ إعادة تسمية": "✏ Rename",
    "📌 إلغاء التثبيت": "📌 Unpin",
    "📌 تثبيت في الأعلى": "📌 Pin to top",
    "🗑 حذف الدردشة": "🗑 Delete chat",
    "إعادة تسمية": "Rename",
    "اسم المحادثة:": "Conversation name:",
    "حذف المحادثة": "Delete conversation",
    "انتظر انتهاء رد المحادثة الحالي قبل الحذف.": "Wait for the current response to finish before deleting.",
    "إعادة التوليد متاحة لآخر رد من LUNA فقط": "Regeneration is available only for LUNA's latest response",
    "تعذر قراءة الملف:": "Could not read file:",
    "اختيار ملفات": "Choose files",
    "كل الملفات (*);;مستندات (*.pdf *.docx *.xlsx *.xlsm *.xls *.pptx);;صور (*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp *.gif);;فيديو (*.mp4 *.mkv *.mov *.avi *.webm);;ملفات نصية وبرمجية (*.txt *.md *.py *.js *.json *.html *.css *.csv *.log *.sql)": "All files (*);;Documents (*.pdf *.docx *.xlsx *.xlsm *.xls *.pptx);;Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp *.gif);;Video (*.mp4 *.mkv *.mov *.avi *.webm);;Text and code (*.txt *.md *.py *.js *.json *.html *.css *.csv *.log *.sql)",
    "رفع صور": "Upload images",
    "صور (*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp *.gif)": "Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp *.gif)",
    "ولدلي صورة": "Generate an image",

    # Projects
    "مشروع جديد": "New project",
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
    "المشاريع": "Projects",
    "ابحث بالاسم أو الوصف أو الوسم…": "Search by name, description, or tag…",
    "حذف المشروع": "Delete project",
    "حفظ التعديلات": "Save changes",
    "الأساسيات": "Basics",
    "وصف المشروع": "Project description",
    "تعليمات المشروع": "Project instructions",
    "تُحفظ كنص مرجعي لهذا المشروع، ولا تُنفَّذ تلقائيًا.": "Saved as reference text for this project; never executed automatically.",
    "الملفات": "Files",
    "إضافة ملفات": "Add files",
    "إزالة المحدد": "Remove selected",
    "الروابط": "Links",
    "إضافة رابط": "Add link",
    "مساحات المشاريع غير متاحة حاليًا؛ تعذّر تهيئة التخزين المحلي.": "Project workspaces are currently unavailable; local storage could not be initialized.",
    "لا توجد مشاريع بعد. أنشئ مشروعًا لتجمع تعليماتك وملفاتك وروابطك في مكان واحد.": "No projects yet. Create one to keep your instructions, files, and links together.",
    "لا توجد نتائج مطابقة للبحث أو الفلتر الحالي.": "No results match the current search or filter.",
    "تعذّر التحقق من الصلاحية:": "Could not verify permission:",
    "تعذّرت قراءة المشاريع:": "Could not read projects:",
    "تعذّر إنشاء المشروع:": "Could not create project:",
    "تعذّر فتح المشروع:": "Could not open project:",
    "تعذّر الحفظ:": "Could not save:",
    "تم إنشاء المشروع": "Project created",
    "تم حفظ المشروع": "Project saved",
    "تم تحديث مرفقات المشروع": "Project attachments updated",
    "تمت إزالة الملف": "File removed",
    "تمت إضافة الرابط": "Link added",
    "تم حذف المشروع": "Project deleted",
    "تعذر إنشاء المشروع": "Could not create project",
    "تعذر تغيير المشروع": "Could not change project",

    # Settings and management sections
    "الوضع": "Mode",
    "حجم الخط": "Font size",
    "استعادة التصميم السابق": "Restore previous design",
    "المزود": "Provider",
    "فحص حساب DeepSeek": "Check DeepSeek account",
    "فحص الحساب اختياري؛ يتطلب DEEPSEEK_API_KEY في ملف .env.": "Account check is optional; it requires DEEPSEEK_API_KEY in the .env file.",
    "مستوى الخصوصية": "Privacy level",
    "عادي": "Normal",
    "متوازن": "Balanced",
    "خاص": "Private",
    "الوضع الخاص يوقف إرسال المحادثات والمرفقات إلى الخدمات السحابية، ويوقف الاستماع والرد الصوتي والتعلم السحابي.": "Private mode stops sending conversations and attachments to cloud services and disables listening, voice replies, and cloud learning.",
    "كلمة التنشيط «LUNA»": "LUNA wake word",
    "الاستماع المستمر": "Continuous listening",
    "صوت LUNA — VoiceTuT المصري": "LUNA voice — Egyptian VoiceTuT",
    "سرعة الكلام": "Speech speed",
    "مستوى صوت LUNA": "LUNA volume",
    "حزمة VoiceTuT جاهزة محليًا:": "VoiceTuT pack available locally:",
    "تم حفظ مجلد النموذج. لم يتم تنزيل أو رفع أي ملف.": "Model folder saved. No files were downloaded or uploaded.",
    "تحسين مزامنة حروف العربية مع حركة الفم": "Improve Arabic character-to-lip synchronization",
    "السماح لـ LUNA بإمساك الهاتف والتابلت والكوب والقلم ومؤشر الليزر وكارت العرض": "Allow LUNA to hold a phone, tablet, cup, pen, laser pointer, and presentation card",
    "ستة مجسمات Procedural محلية خفيفة في عارض TalkingHead فقط: هاتف، تابلت، كوب، قلم، مؤشر ليزر وكارت عرض. يلزم تفعيل الميزة، وكل إمساك أو نقل لليد يحتاج موافقة مستقلة. القبضة والـIK يحتاجان معايرة بصرية على موديل LUNA النهائي.": "Six lightweight local procedural props are supported in the TalkingHead renderer only: phone, tablet, cup, pen, laser pointer, and presentation card. Enable the feature first; each grasp or hand movement requires separate approval. Grasping and IK still need visual calibration with the final LUNA model.",
    "وضع الأداء": "Performance mode",
    "تلقائي حسب الجهاز": "Automatic for this device",
    "اقتصادي": "Low resource",
    "متوازن": "Balanced",
    "أعلى جودة": "Highest quality",
    "السماح بقراءة عناصر الشاشة محليًا عبر Windows UIA": "Allow local screen element reading through Windows UIA",
    "السماح بحفظ واسترجاع سياق المحادثات تلقائيًا": "Allow automatic conversation context saving and retrieval",
    "توسيع الشريط تلقائيًا عند مرور المؤشر": "Expand the sidebar automatically on hover",
    "بدء التشغيل والشريط مطوي": "Start with the sidebar collapsed",
    "تفعيل تمويه الخلفية المستقل للشريط": "Enable independent sidebar background blur",
    "كثافة الطبقة": "Layer opacity",
    "التمويه المستقل متاح على Windows فقط؛ سيبقى الشريط على تأثير الثيم العادي هنا.": "Independent blur is available on Windows only; the sidebar will use the theme's standard effect here.",
    "تمويه Acrylic مستقل للشريط مفعّل.": "Independent Acrylic blur is enabled for the sidebar.",
    "تمويه خلفية مستقل للشريط مفعّل.": "Independent background blur is enabled for the sidebar.",
    "تعذّر تفعيل التمويه على إصدار Windows الحالي؛ تم الحفاظ على مظهر الشريط العادي.": "Blur could not be enabled on this Windows version; the standard sidebar appearance was preserved.",
    "عام": "General",
    "التطوير الذاتي": "Self-improvement",
    "إدارة VEIO": "VEIO management",
    "التطبيقات وSkills": "Apps & Skills",
    "التكاملات وMCP": "Integrations & MCP",
    "غرفة التحكم وLUNA": "Control room & LUNA",
    "التركيز": "Focus",
    "الميزات": "Features",
    "تم حفظ سرعة كلام LUNA للردود القادمة.": "LUNA's speech speed was saved for future replies.",
    "تغيير الشخصية جاهز للحفظ...": "Personality changes are ready to be saved...",
    "تم حفظ صوت LUNA للاستخدام في الردود القادمة.": "LUNA's voice was saved for future replies.",
    "تم حفظ أسلوب شخصية LUNA وتطبيقه على المحادثات القادمة.": "LUNA's personality style was saved and will apply to future conversations.",
    "وضع الخصوصية الحالي:": "Current privacy mode:",
    "إعدادات Focus Assist في Windows": "Windows Focus Assist settings",
    "الوكلاء": "Agents",

    # Vision, agent, study, memory and files pages
    "تدعم LUNA تحليل الصور المرفقة عبر مسار الرؤية الموجود في المحادثة. اختر صورة ثم اكتب سؤالك أو استخدم الطلب الافتراضي.": "LUNA can analyze attached images through the existing chat vision pipeline. Choose an image, then type a question or use the suggested prompt.",
    "هناك طلب آخر قيد التنفيذ. انتظر انتهاءه أولًا.": "Another request is in progress. Wait for it to finish first.",
    "لم تتم إضافة صورة جديدة.": "No new image was added.",
    "تم تجهيز الصورة في المحادثة؛ جارٍ إرسال طلب التحليل.": "The image is ready in the chat; sending the analysis request.",
    "اكتب ما تريد من LUNA تنفيذه...": "Describe what you want LUNA to do…",
    "الشاشة التي ستراها LUNA": "Screen LUNA will use",
    "اختيار الشاشة لا يلتقط صورًا. ستظهر موافقة منفصلة قبل مشاركة صور كل مهمة مع Gemini.": "Selecting a screen does not capture images. Separate approval is required before sharing task screenshots with Gemini.",
    "لا توجد شاشة متاحة": "No screen available",
    "اكتب وصف المهمة أولًا.": "Describe the task first.",
    "تم إرسال المهمة إلى محرك الوكيل؛ ستظهر خطوات التنفيذ والنتيجة في المحادثة.": "The task was sent to the agent engine; execution steps and results will appear in the chat.",
    "اكتب سؤالك الدراسي أو اسم الدرس أو نوع التدريب...": "Enter your study question, lesson, or practice type…",
    "بحث في المرفقات الحالية...": "Search current attachments…",
    "حدد مرفقًا أولًا لأرشفته.": "Select an attachment to archive first.",
    "تمت أرشفة بيانات الملف محليًا؛ الملف الأصلي لم يتغير.": "File metadata was archived locally; the original file was not changed.",
    "تعذرت الأرشفة:": "Archiving failed:",
    "حدد مرفقًا أولًا.": "Select an attachment first.",
    "أضف ملفًا واحدًا على الأقل.": "Add at least one file.",
    "بحث في الذاكرة...": "Search memory…",
    "ابحث داخل الذاكرة...": "Search memory…",
    "ابحث داخل الذاكرة الدلالية...": "Search semantic memory…",
    "حدد معلومة من القائمة أولًا.": "Select an item from the list first.",
    "المعلومة لم تعد موجودة في الذاكرة.": "This memory item no longer exists.",
    "تم حذف المعلومة من الذاكرة الدائمة.": "The item was deleted from persistent memory.",
    "تأكيد حذف الذاكرة": "Confirm memory deletion",
    "هل تريد حذف المعلومة المحددة من ذاكرة LUNA؟": "Do you want to delete the selected item from LUNA's memory?",
    "محرك الذاكرة الدلالية غير متاح في هذه الجلسة.": "The semantic memory engine is unavailable in this session.",
    "لا توجد بيانات يمكن عرضها.": "There is no data to display.",
    "المخزن المحلي: الحذف الدقيق والتصدير متاحان.": "Local store: precise deletion and export are available.",
    "المحرك الخارجي يدعم البحث، لكن لا يوفّر سردًا شاملًا أو حذفًا دقيقًا من هذه الواجهة.": "The external engine supports search, but this interface cannot list all records or delete a specific record.",
    "المحرك الحالي لا يوفّر عرضًا شاملًا. اكتب عبارة بحث لاسترجاع النتائج المتاحة.": "The current engine does not support full listing. Enter a search query to retrieve available results.",
    "حدد ذكرى دلالية أولًا.": "Select a semantic memory item first.",
    "المحرك الحالي لا يدعم الحذف الدقيق؛ لم يتم حذف أي شيء.": "The current engine does not support precise deletion; nothing was deleted.",
    "السجل لا يحتوي على معرّف ثابت؛ لم يتم حذفه.": "The record has no stable ID; it was not deleted.",
    "تم حذف الذكرى المحددة.": "The selected memory item was deleted.",
    "الذكرى غير موجودة أو حُذفت بالفعل.": "The memory item does not exist or has already been deleted.",
    "التصدير الشامل متاح للمخزن المحلي فقط.": "Full export is available only for the local store.",
    "تصدير الذاكرة الدلالية": "Export semantic memory",
    "تأكيد حذف الذكرى الدلالية": "Confirm semantic memory deletion",
    "هل تريد حذف هذه الذكرى المحددة نهائيًا من الذاكرة المحلية؟": "Permanently delete this selected item from local memory?",
    "لا توجد نتائج مطابقة — جرّب كلمة أخرى.": "No matching results — try another search.",
    "ابحث عن أمر أو صفحة…  (Esc للإغلاق)": "Search commands or pages… (Esc to close)",
    "مركز الدراسة — VEIO": "Study Center — VEIO",
    "المعلّم الذكي": "AI Tutor",
    "مسألة جديدة (المعلّم يشرح خطوة واحدة في كل مرة):": "New problem (the tutor explains one step at a time):",
    "إجابتك في الخطوة الحالية:": "Your answer for this step:",
    "اكتب ناتجك أو إجابتك هنا": "Enter your result or answer here",
    "ابدأ الجلسة": "Start session",
    "أرسل الإجابة": "Submit answer",
    "تلميح المعلّم": "Tutor hint",
    "كشف الخطوة": "Reveal step",
    "إغلاق": "Close",
    "توصيات دراستي": "My study recommendations",
    "راجع البطاقات المستحقة": "Review due cards",
    "مهام خطة اليوم": "Today's plan tasks",
    "خطة اليوم": "Today's plan",
    "حصاد اليوم": "Today's summary",
    "المقررات": "Courses",
    "تقرير التقدم": "Progress report",
    "تقدمي الدراسي": "My study progress",
    "البطاقات والامتحانات": "Cards and exams",
    "اختبار تكيفي حسب مستواي": "Adaptive test for my level",
    "امتحان تشخيصي": "Diagnostic exam",
    "الخطط التكيفية": "Adaptive plans",
    "تحديث الخطة حسب تقدمي": "Update plan based on my progress",
    "دفتر الأخطاء": "Mistake notebook",
    "خريطة الإتقان": "Mastery map",
    "ملف المتعلم": "Learner profile",
    "التقارير": "Reports",
    "الذاكرة الدلالية المستمرة": "Persistent semantic memory",
    "الوكيل": "Agent",
    "مساعد الدراسة": "Study assistant",
    "الدراسة": "Study",

    # Apps and integrations
    "التطبيقات والاتصالات": "Apps and connections",
    "تحديث الحالة": "Refresh status",
    "ابحث عن تطبيق: Google، Linear، Slack...": "Search apps: Google, Linear, Slack…",
    "التطبيقات": "Apps",
    "نماذج الذكاء": "AI models",
    "Skills وPlugins": "Skills & Plugins",
    "تستعمل VEIO سجل المهارات ومتجر Claude Plugins الموجودين بالفعل. المهارات تعليمات غير موثوقة؛ لا تمنحها صلاحيات ولا تشغّل scripts تلقائيًا.": "VEIO uses its existing skills registry and Claude Plugins store. Skills are untrusted instructions; they are not granted permissions and scripts are never run automatically.",
    "تعذر تحميل متجر المهارات والإضافات": "Could not load the skills and extensions store",
    "إضافة التطبيق أو إدارة اتصاله": "Add the app or manage its connection",
    "مخزن المفاتيح غير متاح": "Credential store unavailable",
    "تعذر تهيئة مخزن Windows DPAPI. لم يتم حفظ أي سر.": "Could not initialize the Windows DPAPI store. No secret was saved.",
    "بيانات OAuth مطلوبة": "OAuth details required",
    "تعذر حفظ بيانات OAuth": "Could not save OAuth details",
    "خدمة التكاملات غير متاحة": "Integration service unavailable",
    "تعذر تهيئة مدير التكاملات في هذه النسخة.": "Could not initialize the integration manager in this build.",
    "تعذر إعداد التطبيق": "Could not configure the app",
    "جارٍ فتح تسجيل الدخول…": "Opening sign-in…",
    "سيُفتح المتصفح لتسجيل الدخول. بعد الموافقة سيعود VEIO إلى التطبيق.": "Your browser will open for sign-in. After approval, you will return to VEIO.",
    "تم الربط": "Connected",
    "لم يكتمل تسجيل الدخول. راجع رسالة الخطأ ثم أعد المحاولة.": "Sign-in was not completed. Review the error and try again.",
    "إعادة المحاولة": "Try again",
    "التكامل غير متاح": "Integration unavailable",
    "تعذر تهيئة IntegrationHub لهذا الخادم.": "Could not initialize IntegrationHub for this server.",
    "الاتصال مرفوض": "Connection denied",
    "بوابة موافقات VEIO المركزية غير متاحة.": "VEIO's central approval gate is unavailable.",
    "جارٍ اكتشاف الأدوات…": "Discovering tools…",
    "فشل الاتصال؛ راجع العنوان ومفتاح API وسجل الخادم.": "Connection failed; check the endpoint, API key, and server log.",
    "تم الفصل": "Disconnected",
    "تم حذف رموز OAuth المحفوظة.": "Saved OAuth tokens were deleted.",
    "اتصال ": "Connect ",
    "نوع الاتصال:": "Connection type:",
    "OAuth 2.1": "OAuth 2.1",
    "مفتاح API": "API key",
    "الصلاحيات والبيانات:": "Access and data:",
    "المتطلبات:": "Requirements:",
    "المصدر الرسمي": "Official source",
    "عنوان الرجوع الذي يجب تسجيله في تطبيق المطوّر:": "Callback URL to register in your developer app:",
    "نطاقات OAuth — يديرها مزود الخدمة للتطبيقات المدمجة": "OAuth scopes — managed by the provider for built-in apps",
    "نطاقات موصل VEIO المدمج ثابتة لمنع توسيع الصلاحيات دون قصد.": "Scopes for VEIO's built-in connector are fixed to prevent accidental permission expansion.",
    "إعادة الاختبار / تسجيل الدخول": "Retest / sign in",
    "تسجيل الدخول": "Sign in",
    "فصل الجلسة": "Disconnect session",
    "إزالة إعداد التطبيق من VEIO": "Remove app configuration from VEIO",
    "ألصق المفتاح هنا — لن يظهر بعد الحفظ": "Paste the key here — it will not be shown again after saving",
    "حفظ المفتاح المشفّر": "Save encrypted key",
    "حذف المفتاح": "Delete key",
    "اختبار الاتصال واكتشاف الأدوات": "Test connection and discover tools",
    "إزالة إعداد الخادم ومفتاحه": "Remove server configuration and key",
    "إغلاق": "Close",
    "تم حفظ المفتاح داخل مخزن Windows DPAPI.": "The key was saved in the Windows DPAPI store.",
    "تم الحفظ": "Saved",
    "حُفظ المفتاح مشفرًا على هذا الجهاز. لن يُعرض مرة أخرى.": "The key was encrypted on this device and will not be shown again.",
    "تم حذف المفتاح من هذا الجهاز.": "The key was removed from this device.",
    "تعذر فصل التطبيق": "Could not disconnect the app",
    "اسم الخادم": "Server name",
    "OAuth 2.1 (تسجيل بالمتصفح)": "OAuth 2.1 (browser sign-in)",
    "API Key (مخزن DPAPI)": "API key (DPAPI store)",
    "API Key — لا يُكتب في integrations.json": "API key — do not put this in integrations.json",
    "OAuth Client ID (اختياري إذا كان الخادم يدعم DCR)": "OAuth Client ID (optional if the server supports DCR)",
    "Public client (بدون Secret)": "Public client (no secret)",
    "OAuth scopes (اختياري)": "OAuth scopes (optional)",
    "إضافة إعداد الخادم": "Add server configuration",
    "مفتاح مطلوب": "Key required",
    "أدخل API Key أو اختر OAuth 2.1.": "Enter an API key or choose OAuth 2.1.",
    "بيانات OAuth غير مكتملة": "Incomplete OAuth details",
    "أدخل Client ID بجانب Client Secret، أو اترك الاثنين فارغين لاستخدام DCR.": "Enter a Client ID and Client Secret, or leave both empty to use DCR.",
    "Client Secret مطلوب": "Client Secret required",
    "طريقة المصادقة المختارة تتطلب Client Secret.": "The selected authentication method requires a Client Secret.",
    "مخزن Windows DPAPI غير متاح.": "The Windows DPAPI store is unavailable.",
    "لم يتم حفظ أي بيانات اعتماد.": "No credentials were saved.",
    "تعذر إضافة الخادم": "Could not add server",
    "ربط ": "Connect ",
    "API Key — محفوظ محليًا ومشفّر": "API key — stored locally and encrypted",
    "لن يتم إرسال طلب اختبار مدفوع تلقائيًا. بعد حفظ المفتاح يمكنك اختيار النموذج وإرسال رسالة تجريبية بنفسك.": "No paid test request is sent automatically. After saving the key, you can select the model and send a test message yourself.",
    "حفظ واختيار النموذج": "Save and select model",
    "تم إعداد النموذج": "Model configured",
    "لم يتم تنفيذ طلب API تلقائي.": "No API request was sent automatically.",

    # Skills, plugins and MCP
    "استيراد إضافة موقّعة": "Import signed extension",
    "محرك إضافات Python غير متاح.": "The Python extension engine is unavailable.",
    "وحدة التحقق الاختيارية غير متاحة في هذه النسخة.": "The optional verification module is unavailable in this build.",
    "استيراد حزمة Python موقّعة — VEIO": "Import signed Python package — VEIO",
    "استيراد إضافة من إصدار GitHub موثّق": "Import an extension from a verified GitHub release",
    "اختر ملف ZIP الموقّع": "Choose the signed ZIP file",
    "اختر ملف .sigstore.json المصاحب": "Choose the accompanying .sigstore.json file",
    "اختيار ZIP": "Choose ZIP",
    "اختيار التوقيع": "Choose signature",
    "release فقط": "Release only",
    "التحقق من التوقيع ومعاينة الإضافة": "Verify signature and preview extension",
    "تثبيت الحزمة بعد التحقق": "Install package after verification",
    "اختر الملفين وأدخل هوية Workflow التي وقّعت الإصدار.": "Choose both files and enter the Workflow identity that signed the release.",
    "ستظهر هنا نتيجة التحقق وبصمة الحزمة ومعاينة ملفات الإضافة.": "Verification results, package fingerprint, and extension file preview will appear here.",
    "فشل التحقق أو التثبيت:": "Verification or installation failed:",
    "بيانات ناقصة": "Missing information",
    "اختر ملف ZIP وملف التوقيع واكتب المستودع واسم Workflow ومسار ملفه ووسم الإصدار.": "Choose the ZIP and signature files, then enter the repository, Workflow name and file path, and release tag.",
    "جارٍ التحقق من Sigstore وجذر الثقة وسجل الشفافية...": "Verifying Sigstore, the trust root, and transparency log…",
    "لم يتم تثبيت شيء. يتم التحقق من الملف المحدد في الخلفية.": "Nothing has been installed. The selected file is being verified in the background.",
    "هوية الناشر التي تم التحقق منها:": "Verified publisher identity:",
    "معاينة plugin.py (لم يتم تشغيله):": "plugin.py preview (not executed):",
    "نجح التحقق من توقيع وهوية الإصدار. راجع الكود قبل التثبيت.": "The release signature and identity were verified. Review the code before installation.",
    "تأكيد تثبيت حزمة موثّقة": "Confirm verified package installation",
    "سيُعاد التحقق من التوقيع قبل التثبيت. لن يتم تشغيل الإضافة.": "The signature will be verified again before installation. The extension will not be executed.",
    "جارٍ إعادة التحقق من التوقيع ثم تثبيت الملفين المسموحين...": "Re-verifying the signature, then installing the two allowed files…",
    "تم التحقق والتثبيت بنجاح. لم يتم تشغيل الإضافة.": "Verification and installation succeeded. The extension was not executed.",
    "إضافة  ▾": "Add  ▾",
    "متجر الإضافات والمكونات — VEIO": "Extensions and components store — VEIO",
    "متجر الإضافات والمكونات": "Extensions and components store",
    "اكتشف مهارات LUNA ومصادر الأدوات والإضافات. كل بطاقة توضح المصدر وطريقة الإضافة؛ لن يتم تثبيت أو تشغيل أي مكوّن لمجرد فتح المتجر.": "Explore LUNA skills, tool sources, and extensions. Each card shows its source and installation method; opening the store never installs or runs a component.",
    "ابحث في الإضافات والمصادر...": "Search extensions and sources…",
    "كل الأنواع": "All types",
    "الصحة والعادات العامة": "Health and general habits",
    "المهارات": "Skills",
    "التسوق والمقارنة": "Shopping and comparison",
    "الترفيه والموسيقى": "Entertainment and music",
    "الأتمتة وسير العمل": "Automation and workflows",
    "السفر والتخطيط": "Travel and planning",
    "التواصل": "Communication",
    "التعلم والمذاكرة": "Learning and study",
    "تنظيم اليوم": "Daily organization",
    "خدمات Google": "Google services",
    "الملاحظات": "Notes",
    "المال والميزانية": "Money and budgeting",
    "المنزل الذكي": "Smart home",
    "الطعام والوجبات": "Food and meals",
    "التصميم": "Design",
    "التطوير والمشاريع": "Development and projects",
    "البحث والويب": "Research and web",
    "قواعد البيانات": "Databases",
    "التحكم في الكمبيوتر": "Computer control",
    "الإنتاجية والتقويم": "Productivity and calendar",
    "خوادم MCP": "MCP servers",
    "مراجع التطوير": "Development references",
    "إضافات Python": "Python extensions",
    "مصادر جاهزة للاستكشاف": "Ready-to-explore sources",
    "لا توجد نتائج مطابقة. جرّب كلمة بحث أو تصنيفًا آخر.": "No matching results. Try another search term or category.",
    "المتجر": "Store",
    "الإضافات المثبتة على جهازك": "Extensions installed on your device",
    "من هنا تراجع ما أضفته إلى VEIO وتنتقل إلى صفحة إدارة كل نوع.": "Review what you added to VEIO and open the management page for each type.",
    "مهارات LUNA": "LUNA skills",
    "تعليمات ومهارات متاحة للمحادثة والمهام.": "Instructions and skills available for chats and tasks.",
    "إدارة المهارات": "Manage skills",
    "خوادم خارجية محفوظة في إعدادات التكاملات.": "External servers saved in integration settings.",
    "إدارة خوادم MCP": "Manage MCP servers",
    "إضافات محلية؛ تشغيلها يحتاج Eryx وموافقة منفصلة.": "Local extensions; execution requires Eryx and separate approval.",
    "إدارة إضافات Python": "Manage Python extensions",
    "التكاملات الأصلية ومحركات VEIO": "Native integrations and VEIO engines",
    "تحديث الحالة": "Refresh status",
    "إضافة مهارة من GitHub": "Add skill from GitHub",
    "فحص المصدر ومعاينته": "Inspect and preview source",
    "إنشاء مهارة محلية": "Create local skill",
    "أنشئ مسودة SKILL.md، أضف حالات تقييم، وافحصها قبل النشر.": "Create a SKILL.md draft, add evaluation cases, and validate it before publishing.",
    "أو استورد مهارة من جهازك:": "Or import a skill from your device:",
    "اختيار ملف ZIP": "Choose ZIP file",
    "مجلد Skill": "Skill folder",
    "ملف SKILL.md": "SKILL.md file",
    "مجلد Claude Plugin": "Claude Plugin folder",
    "فحص واستيراد من GitHub": "Inspect and import from GitHub",
    "ستظهر هنا بيانات المهارة ونتيجة فحص الأمان قبل التثبيت.": "Skill details and security scan results will appear here before installation.",
    "تثبيت المهارة بعد المراجعة": "Install skill after review",
    "تحديث القائمة": "Refresh list",
    "المهارات المتاحة لـ LUNA": "Skills available to LUNA",
    "ابحث في اسم المهارة أو وصفها...": "Search skill names or descriptions…",
    "كل التصنيفات": "All categories",
    "برمجة وتطوير": "Coding and development",
    "تصميم وواجهات": "Design and interfaces",
    "بحث وتحليل": "Research and analysis",
    "إنتاجية ومهام": "Productivity and tasks",
    "صوت وصورة": "Audio and video",
    "أخرى": "Other",
    "صحة ورفاه": "Health and wellness",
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
    "ابحث في مستودعات GitHub العامة التي تنشر مهارات Agent Skills.": "Search public GitHub repositories that publish Agent Skills.",
    "البحث في GitHub": "Search GitHub",
    "مستودعات المهارات": "Skill repositories",
    "استكشاف المهارات داخل المستودع المحدد": "Explore skills in the selected repository",
    "المهارات التي تم العثور عليها": "Skills found",
    "استخدام رابط المهارة المحددة للمعاينة والتثبيت": "Use the selected skill link to preview and install",
    "البحث يستخدم واجهة GitHub العامة وقد يخضع لحدود الطلبات.": "Search uses the public GitHub API and may be subject to rate limits.",
    "اكتشف مهارات": "Discover skills",
    "ابحث في مستودعات GitHub عن خوادم MCP حقيقية.": "Search GitHub repositories for real MCP servers.",
    "مستودعات MCP التي عُثر عليها": "MCP repositories found",
    "فتح المستودع وقراءة README": "Open repository and read README",
    "تجهيز نموذج ربط يدوي": "Prepare a manual connection template",
    "البحث يقرأ بيانات GitHub العامة فقط. لن يتم تثبيت خادم أو الاتصال به تلقائيًا.": "Search reads public GitHub data only. No server is installed or connected automatically.",
    "اكتشف خوادم MCP": "Discover MCP servers",
    "استيراد حزمة ZIP موقّعة من GitHub": "Import signed ZIP package from GitHub",
    "التحقق بـSigstore متاح.": "Sigstore verification is available.",
    "استيراد إضافة Python محلية": "Import local Python extension",
    "اختر مجلدًا يحتوي veio-plugin.json وplugin.py فقط": "Choose a folder containing only veio-plugin.json and plugin.py",
    "اختيار مجلد": "Choose folder",
    "فحص ومعاينة": "Inspect and preview",
    "تثبيت الإضافة": "Install extension",
    "إضافات Python المثبتة": "Installed Python extensions",
    "إزالة الإضافة المحددة": "Remove selected extension",
    "تشغيل بموافقة منفصلة": "Run with separate approval",
    "مدخلات التشغيل — JSON فقط": "Execution input — JSON only",
    "نتيجة الإضافة أو سبب الرفض سيظهر هنا.": "The extension result or rejection reason will appear here.",
    "تسجيل خادم MCP مخصص": "Register custom MCP server",
    "اسم الخادم الظاهر": "Display name for the server",
    "استخدم OAuth 2.1 + PKCE بدل مفتاح API": "Use OAuth 2.1 + PKCE instead of an API key",
    "إضافة الخادم": "Add server",
    "تسجيل الدخول / الاتصال": "Sign in / connect",
    "فصل جلسة OAuth": "Disconnect OAuth session",
    "إزالة الخادم المحدد": "Remove selected server",
    "إنشاء مهارة جديدة — VEIO": "Create new skill — VEIO",
    "متى ينبغي للونا استخدام هذه المهارة؟": "When should LUNA use this skill?",
    "اختياري: Windows 10/11 أو برامج محددة": "Optional: Windows 10/11 or specific applications",
    "لا توجد مسودة بعد.": "No draft yet.",
    "إنشاء مسودة": "Create draft",
    "حفظ حالات التقييم": "Save evaluation cases",
    "فحص المسودة": "Validate draft",
    "نشر للونا بعد التأكيد": "Publish to LUNA after confirmation",
    "تصدير .skill": "Export .skill",

    # Features, groups and dialogs
    "المجموعة متوقفة": "Group is disabled",
    "فعّل ميزات المجموعة الأولى من مركز المهارات أولًا.": "Enable Group 1 features in the Skills Center first.",
    "المجموعة الأولى: الأساسيات — 8 ميزات تشغيلية": "Group 1: Core — 8 operational features",
    "المجموعة الأولى — كل تبويب يحتوي أدوات فعلية. الإضافات والمهارات لا تشغّل أكوادًا خارجية؛ التنفيذ محصور في الإجراءات المحلية المسموح بها.": "Group 1 — each tab contains working tools. Extensions and skills do not run external code; execution is limited to approved local actions.",
    "مفاتيح تشغيل مستقلة لميزات المجموعة الأولى": "Independent switches for Group 1 features",
    "١. الموديلات والمزودون": "1. Models and providers",
    "اسم المزود مثل Groq / OpenAI": "Provider name, e.g. Groq / OpenAI",
    "اسم الموديل": "Model name",
    "رابط API اختياري https://...": "Optional API endpoint https://…",
    "اسم متغير المفتاح فقط مثل GROQ_API_KEY": "Environment variable name only, e.g. GROQ_API_KEY",
    "إضافة موديل": "Add model",
    "تحديث القائمة": "Refresh list",
    "حذف المحدد": "Remove selected",
    "تعيين كموديل نشط": "Set as active model",
    "تعذر إضافة الموديل": "Could not add model",
    "حذف موديل": "Delete model",
    "اختر الموديل:": "Choose model:",
    "الموديل لم يعد موجودًا في السجل.": "The model is no longer in the registry.",
    "تفعيل موديل": "Activate model",
    "اختر الموديل والمزود:": "Choose model and provider:",
    "تعذر تفعيل الموديل": "Could not activate model",
    "٢. المهام المركبة": "2. Compound tasks",
    "اسم المهمة": "Task name",
    "بحث الذاكرة": "Memory search",
    "بحث المعرفة": "Knowledge search",
    "نص البحث (يُستخدم مع البحث فقط)": "Search text (used only with search actions)",
    "خطة متعددة الخطوات اختيارية — كل سطر: اسم الخطوة | الإجراء | نص البحث": "Optional multi-step plan — each line: step name | action | search text",
    "إنشاء خطة المهمة": "Create task plan",
    "تنفيذ الخطوة": "Run step",
    "٣. المهارات وإعادة التشغيل": "3. Skills and replay",
    "اسم المهارة": "Skill name",
    "وصف المهارة": "Skill description",
    "عبارة البحث (اختياري)": "Search phrase (optional)",
    "لا توجد مهارات مسجلة.": "No registered skills.",
    "تشغيل مهارة": "Run skill",
    "اختر مهارة:": "Choose skill:",
    "تعذر التسجيل": "Could not register",
    "تعذر التشغيل": "Could not run",
    "تسجيل مهارة": "Register skill",
    "تشغيل مهارة": "Run skill",
    "٤. مراقبة الكمبيوتر": "4. Computer monitoring",
    "تحديث حالة الجهاز والعمليات": "Refresh device and process status",
    "٥. النسخ الاحتياطي والاستعادة": "5. Backup and restore",
    "تأكيد الاستعادة": "Confirm restore",
    "الاستعادة قد تستبدل ملفات حالية. هل أنشأت نسخة احتياطية حديثة وتريد المتابعة؟": "Restoring may replace existing files. Have you made a recent backup, and do you want to continue?",
    "إنشاء نسخة": "Create backup",
    "استعادة المحدد": "Restore selected",
    "تحديث النسخ": "Refresh backups",
    "٦. فريق المساعدين": "6. Specialist team",
    "تفعيل المساعد المختار": "Activate selected specialist",
    "٧. خريطة المعرفة": "7. Knowledge map",
    "بناء الخريطة من الذاكرة المحلية": "Build map from local memory",
    "٨. مصنع المهارات": "8. Skill factory",
    "اسم المهارة الجديدة": "New skill name",
    "وصف ما تفعله": "Describe what it does",
    "إنشاء حزمة مهارة آمنة": "Create safe skill package",
    "بريفينج الصباح": "Morning briefing",
    "مصادر محلية مباشرة": "Live local sources",
    "المجموعة التاسعة: الأنوية المحلية — 10 ميزات": "Group 9: Local cores — 10 features",
    "تشغيل كل ميزات المجموعة التاسعة": "Enable all Group 9 features",
    "تفعيل هذه الميزة": "Enable this feature",
    "المجموعة العاشرة: المختبرات والخطط — 16 ميزة": "Group 10: Labs and plans — 16 features",
    "تشغيل كل ميزات المجموعة العاشرة": "Enable all Group 10 features",
    "المجموعة الحادية عشرة: الأجهزة والإدراك — 6 ميزات": "Group 11: Devices and perception — 6 features",
    "تشغيل كل ميزات المجموعة الحادية عشرة": "Enable all Group 11 features",
    "المجموعة الثانية عشرة: الملفات والوقت والتشخيص — 4 ميزات": "Group 12: Files, time, and diagnostics — 4 features",
    "تشغيل كل ميزات المجموعة الثانية عشرة": "Enable all Group 12 features",
    "المجموعة الثالثة عشرة: الأرشيف والحقوق والأدلة — 6 ميزات": "Group 13: Archive, rights, and evidence — 6 features",
    "تشغيل كل ميزات المجموعة الثالثة عشرة": "Enable all Group 13 features",
    "القدرات الإضافية: عقل لونا الموصول — 12 خدمة": "Additional capabilities: LUNA connected brain — 12 services",
    "التعلم المستقل:": "Independent learning:",
    "إيقاف الطوارئ": "Emergency stop",
    "ألغِ إيقاف الطوارئ قبل تطبيق أي تعديل.": "Disable the emergency stop before applying changes.",
    "جاري تنفيذ الاقتراح في الخلفية...": "Applying suggestion in the background…",
    "ألغِ إيقاف الطوارئ قبل تطبيق تعديلات التطوير الذاتي.": "Disable the emergency stop before applying self-improvement changes.",
    "لا توجد اقتراحات معلّقة لقبولها.": "There are no pending suggestions to accept.",
    "تأكيد قبول الكل": "Confirm accept all",
    "اقتراح": "Suggestion",
    "اقتراح تطوير": "Improvement suggestion",
    "المشكلة": "Problem",
    "لا يوجد شرح.": "No explanation.",
    "الحل المقترح": "Proposed solution",
    "لم يتم تحديد حل.": "No solution was specified.",
    "الفائدة": "Benefit",
    "غير محددة": "Not specified",
    "الموقع": "Location",
    "غير معروف": "Unknown",
    "غير محدد": "Unspecified",
    "✓ قبول": "✓ Accept",
    "✕ رفض": "✕ Reject",
    "تم رفض الاقتراح.": "Suggestion rejected.",
    "لا توجد اقتراحات في هذا القسم حالياً.": "There are no suggestions in this section right now.",
    "إيقاف الطوارئ": "Emergency stop",
    "الأنظمة الشخصية": "Personal systems",
    "الصلاحيات": "Permissions",
    "تم رفض التغيير": "Change denied",
    "المشروعات": "Projects",
    "محادثة عامة": "General chat",
    "تعليمات المشروع": "Project instructions",
    "المكتبة المطلوبة": "Required library",
    "مصادر الإنترنت": "Web sources",
    "تأكيد تعديل المشروع": "Confirm project change",
    "تم إعداد النظام": "System configured",
    "موافق": "OK",
    "نعم": "Yes",
    "لا": "No",
    "الاسم:": "Name:",
    "الوصف:": "Description:",
    "الحالة:": "Status:",
    "المسار:": "Path:",
    "المصدر:": "Source:",
    "الترخيص:": "License:",
    "اللغة:": "Language:",
    "المدة:": "Duration:",
    "النتيجة:": "Result:",
    "المتطلبات:": "Requirements:",
    "النوع:": "Type:",
    "التفاصيل": "Details",
    "فتح المصدر": "Open source",
    "المتابعة": "Continue",
    "إغلاق النافذة": "Close window",

    # Archives, integrations, study and personal systems
    "الأرشيف الذكي": "Smart archive",
    "ابحث باسم الملف أو مساره...": "Search by file name or path…",
    "＋ إضافة ملفات": "＋ Add files",
    "فتح المجلد": "Open folder",
    "إضافة وسم": "Add tag",
    "إزالة السجل": "Remove record",
    "كشف التكرار": "Find duplicates",
    "بدون انتهاء": "Never expire",
    "حفظ سياسة الاحتفاظ": "Save retention policy",
    "معاينة/تنظيف السجلات المنتهية": "Preview / purge expired records",
    "الاحتفاظ بالأيام:": "Retention days:",
    "لم يتم اختيار ملف بعد": "No file selected",
    "اختيار ملف من الجهاز": "Choose file from device",
    "إضافة إلى الأرشيف": "Add to archive",
    "وسوم الملف الجديد، افصل بينها بفاصلة (مثال: دراسة، مهم)": "Tags for the new file, separated by commas (e.g. study, important)",
    "استخراج النص وحفظه محليًا للبحث داخل محتوى المستند": "Extract text and store it locally to search document contents",
    "ابحث باسم الملف أو مساره أو النص المستخرج…": "Search by file name, path, or extracted text…",
    "تصفية حسب الوسم": "Filter by tag",
    "بحث": "Search",
    "وسوم العنصر المحدد": "Tags for selected item",
    "حفظ الوسوم": "Save tags",
    "عرض النص المستخرج": "View extracted text",
    "إزالة سجل الفهرس": "Remove index record",
    "سياسة الاحتفاظ بسجلات الأرشيف": "Archive record retention policy",
    "عدد الأيام — اتركه فارغًا للاحتفاظ بلا انتهاء": "Number of days — leave blank to keep records indefinitely",
    "حفظ السياسة": "Save policy",
    "معاينة السجلات المنتهية": "Preview expired records",
    "تنظيف السجلات المنتهية": "Purge expired records",
    "التكاملات وحالة الأنظمة": "Integrations and system status",
    "اختبار الاتصال": "Test connection",
    "سجل تشخيص محلي؛ لا ينفذ اتصالًا عند فتح هذه اللوحة.": "Local diagnostic log; opening this panel does not connect to anything.",
    "موقوف في وضع الخصوصية الخاص — لا يتم اختبار أي اتصال خارجي.": "Disabled in private mode — no external connection is tested.",
    "جارٍ الاختبار...": "Testing…",
    "تعذر قراءة حالة التركيز:": "Could not read focus status:",
    "تعذر بدء التركيز:": "Could not start focus:",
    "تعذر إيقاف التركيز:": "Could not stop focus:",
    "تعذر فتح إعدادات Windows:": "Could not open Windows settings:",
    "فحص النوافذ المفتوحة": "Scan open windows",
    "إدارة مهارة فهم الشاشة": "Manage screen-understanding skill",
    "تظهر هنا أسماء النوافذ المرئية بعد طلب الفحص.": "Visible window names will appear here after you request a scan.",
    "وضع التركيز يكتم إشعارات VEIO أثناء جلسة محددة ويؤجل المبادرات.": "Focus mode silences VEIO notifications during a timed session and postpones proactive prompts.",
    "لا يغيّر إعدادات Windows دون اختيارك.": "It does not change Windows settings without your choice.",
    "مدة الجلسة": "Session duration",
    "السماح بالتذكيرات الصريحة أثناء التركيز": "Allow explicit reminders during focus",
    "ابدأ التركيز": "Start focus",
    "أوقف التركيز": "Stop focus",
    "افتح إعدادات Focus Assist في Windows": "Open Focus Assist settings in Windows",
    "مركز الدراسة — VEIO": "Study Center — VEIO",
    "مسألة جديدة (المعلّم يشرح خطوة واحدة في كل مرة):": "New problem (the tutor explains one step at a time):",
    "مثل: جسم كتلته 3 كجم يتسارع 4 م/ث². ما القوة؟": "Example: An object with a mass of 3 kg accelerates at 4 m/s². What is the force?",
    "إجابتك في الخطوة الحالية:": "Your answer for this step:",
    "اكتب ناتجك أو إجابتك هنا": "Enter your result or answer here",
    "درّسني:": "Teach me:",
    "إجابة المعلّم:": "Tutor answer:",
    "الجلسة بتتكمل في محادثة LOKY، ولو قفلت التطبيق ترجع تلاقي الجلسة محفوظة.": "The session continues in the LOKY chat. If you close the app, the session will still be saved.",
    "يفتح نافذة مركز الدراسة فوق بيانات study_data المحلية الحالية.": "Opens the Study Center using the current local study_data.",
    "توصيات دراستي": "My study recommendations",
    "راجع البطاقات المستحقة": "Review due cards",
    "راجع بطاقاتي": "Review my cards",
    "مهام خطة اليوم": "Today's plan tasks",
    "خطة اليوم": "Today's plan",
    "حصاد اليوم": "Today's summary",
    "المقررات": "Courses",
    "تقرير التقدم": "Progress report",
    "تقدمي الدراسي": "My study progress",
    "البطاقات والامتحانات": "Cards and exams",
    "اختبار تكيفي حسب مستواي": "Adaptive test for my level",
    "اختبار تكيفي 10 أسئلة": "Adaptive 10-question test",
    "امتحان تشخيصي": "Diagnostic exam",
    "اعمل اختبار تشخيصي": "Run a diagnostic test",
    "امتحان سريع 5 أسئلة": "Quick 5-question exam",
    "اعمل امتحان سريع 5 سؤال": "Run a quick 5-question exam",
    "الخطط التكيفية": "Adaptive plans",
    "تحديث الخطة حسب تقدمي": "Update plan based on my progress",
    "حدّث خطتي": "Update my plan",
    "دفتر الأخطاء": "Mistake notebook",
    "تدريب على أخطائي": "Practice my mistakes",
    "دربني على أخطائي": "Train me on my mistakes",
    "درس علاجي من أخطائي": "Remedial lesson from my mistakes",
    "اعمل درس علاجي": "Create a remedial lesson",
    "خريطة الإتقان": "Mastery map",
    "درس علاجي للأضعف": "Remedial lesson for my weakest topic",
    "تقييم مستوايا": "Assess my level",
    "ملف المتعلم": "Learner profile",
    "التقارير": "Reports",
    "المدرب الشخصي": "Personal coach",
    "الخزنة المالية": "Finance vault",
    "مختبر الأفكار": "Idea lab",
    "إدارة الوقت": "Time management",
    "تمارين القوة أو الإنجليزية": "Strength training or English practice",
    "المهارة": "Skill",
    "المهارة المسجلة": "Registered skill",
    "الجلسات المستهدفة أسبوعيًا": "Target sessions per week",
    "مدة الجلسة بالدقائق": "Session duration in minutes",
    "ملاحظات": "Notes",
    "إضافة مهارة": "Add skill",
    "تسجيل جلسة": "Log session",
    "ربط بروتين يومي": "Link to daily routine",
    "تحديث التقرير": "Refresh report",
    "الموضوع الذي تريد أفكارًا عنه": "Topic you want ideas about",
    "الفكرة المحفوظة": "Saved idea",
    "توليد أفكار محلية": "Generate local ideas",
    "اعتماد الفكرة": "Approve idea",
    "رفض الفكرة": "Reject idea",
    "الجلسة": "Session",
    "المدة بالدقائق": "Duration in minutes",
    "تسجيل إنجاز الروتين. السلسلة الحالية:": "Routine completion recorded. Current streak:",
}

_DYNAMIC_PATTERNS: tuple[tuple[re.Pattern[str], Callable[[re.Match[str]], str]], ...] = (
    (
        re.compile(r"المزود: (.+?) \| نموذج المحادثة الحالي: (.+?) — اضغط لتغيير الموديل"),
        lambda m: f"Provider: {m.group(1)} | Current chat model: {m.group(2)} — Click to change model",
    ),
    (
        re.compile(r"المزود الحالي: (.+?) — اضغط للتغيير"),
        lambda m: f"Current provider: {m.group(1)} — Click to switch",
    ),
    (
        re.compile(r"الموديل الحالي: (.+?) — اضغط لتغيير الموديل"),
        lambda m: f"Current model: {m.group(1)} — Click to change model",
    ),
    (
        re.compile(r"حساب: (.+?) — الإعدادات"),
        lambda m: f"Account: {m.group(1)} — Settings",
    ),
    (
        re.compile(r"المزود: (.+?)  ·  النموذج: (.+?)  ·  (.+)"),
        lambda m: f"Provider: {m.group(1)}  ·  Model: {m.group(2)}  ·  {m.group(3)}",
    ),
    (
        re.compile(r"معلّقة: (\d+) \| مقبولة: (\d+) \| مرفوضة: (\d+)"),
        lambda m: f"Pending: {m.group(1)} | Accepted: {m.group(2)} | Rejected: {m.group(3)}",
    ),
    (
        re.compile(r"عدد الذكريات المعروضة: (\d+) / الإجمالي: (\d+)"),
        lambda m: f"Memories shown: {m.group(1)} / Total: {m.group(2)}",
    ),
    (
        re.compile(r"عدد المرفقات الجاهزة: (\d+)"),
        lambda m: f"Ready attachments: {m.group(1)}",
    ),
    (
        re.compile(r"📎 المرفقات: (.*)"),
        lambda m: f"📎 Attachments: {m.group(1)}",
    ),
    (
        re.compile(r"الخطوة التالية: (.*)"),
        lambda m: f"Next step: {m.group(1)}",
    ),
    (
        re.compile(r"تم حفظ (\d+) حالة تقييم\."),
        lambda m: f"Saved {m.group(1)} evaluation cases.",
    ),
    (
        re.compile(r"تم تصدير (\d+) ذكرى إلى الملف الذي اخترته\."),
        lambda m: f"Exported {m.group(1)} memories to the selected file.",
    ),
    (
        re.compile(r"تم تصدير (\d+) حركة إلى: (.*)"),
        lambda m: f"Exported {m.group(1)} transactions to: {m.group(2)}",
    ),
    (
        re.compile(r"تم تسجيل إنجاز الروتين\. السلسلة الحالية: (\d+) يوم\."),
        lambda m: f"Routine completion recorded. Current streak: {m.group(1)} days.",
    ),
    (
        re.compile(r"تم حفظ (\d+) فكرة\. استدعاءات النموذج: (\d+)\. أخطاء النموذج: (\d+)\."),
        lambda m: f"Saved {m.group(1)} ideas. Model calls: {m.group(2)}. Model errors: {m.group(3)}.",
    ),
)


def translate_text(value: object, language: str = "en") -> str:
    """Translate a known UI string; unknown or user-provided text is preserved."""
    text = str(value or "")
    if str(language).lower().startswith("ar"):
        return text
    exact = EN_TRANSLATIONS.get(text)
    if exact is not None:
        return exact
    for pattern, render in _DYNAMIC_PATTERNS:
        match = pattern.fullmatch(text)
        if match:
            return render(match)
    return text


def _translate_property(widget, key: str, getter: Callable[[], str], setter: Callable[[str], None], language: str) -> None:
    try:
        current = str(getter() or "")
        if not current:
            return
        source_key = f"_veio_i18n_source_{key}"
        rendered_key = f"_veio_i18n_rendered_{key}"
        original = widget.property(source_key)
        rendered = widget.property(rendered_key)
        if original is None or current != rendered:
            original = current
            widget.setProperty(source_key, original)
        target = translate_text(original, language)
        if target != current:
            setter(target)
        widget.setProperty(rendered_key, target)
    except (RuntimeError, TypeError, AttributeError):
        return


def apply_language(root=None, language: str = "en", *, include_hidden: bool = False) -> int:
    """Translate Qt UI labels, placeholders, tooltips, tabs, menus, and combo labels.

    Only known interface strings are translated. User input, conversation content,
    project metadata, model IDs, file names, and arbitrary provider output are left
    untouched. Original source strings are retained on each widget so switching
    back to Arabic is lossless and live status updates can be translated later.
    """
    try:
        from PySide6.QtGui import QAction
        from PySide6.QtWidgets import (
            QApplication,
            QAbstractButton,
            QComboBox,
            QGroupBox,
            QLabel,
            QLineEdit,
            QMenu,
            QPlainTextEdit,
            QTabWidget,
            QTextEdit,
            QWidget,
        )
    except Exception:
        return 0

    app = root if isinstance(root, QApplication) else QApplication.instance()
    if app is None:
        return 0
    if root is None or isinstance(root, QApplication):
        top_levels = list(app.topLevelWidgets())
    elif isinstance(root, QWidget):
        top_levels = [root]

    widgets: list[QWidget] = []
    seen: set[int] = set()
    for top in top_levels:
        candidates = [top] + list(top.findChildren(QWidget))
        for widget in candidates:
            marker = id(widget)
            if marker in seen:
                continue
            seen.add(marker)
            if not include_hidden and not widget.isVisible():
                continue
            widgets.append(widget)

    changed = 0
    text_widgets = (QLabel, QAbstractButton, QGroupBox)
    for widget in widgets:
        if isinstance(widget, QWidget):
            _before = (
                widget.windowTitle() if widget.isWindow() else ""
            )
            if _before:
                old = _before
                _translate_property(widget, "window_title", widget.windowTitle, widget.setWindowTitle, language)
                changed += int(widget.windowTitle() != old)
            _tooltip = widget.toolTip()
            _translate_property(widget, "tooltip", widget.toolTip, widget.setToolTip, language)
            changed += int(widget.toolTip() != _tooltip)
            _status = widget.statusTip()
            _translate_property(widget, "status_tip", widget.statusTip, widget.setStatusTip, language)
            changed += int(widget.statusTip() != _status)
            _whats = widget.whatsThis()
            _translate_property(widget, "whats_this", widget.whatsThis, widget.setWhatsThis, language)
            changed += int(widget.whatsThis() != _whats)
            _accessible = widget.accessibleName()
            _translate_property(widget, "accessible_name", widget.accessibleName, widget.setAccessibleName, language)
            changed += int(widget.accessibleName() != _accessible)
        if isinstance(widget, text_widgets):
            old = widget.text() if isinstance(widget, (QLabel, QAbstractButton)) else widget.title()
            if isinstance(widget, QGroupBox):
                getter, setter = widget.title, widget.setTitle
                key = "title"
            else:
                getter, setter = widget.text, widget.setText
                key = "text"
            _translate_property(widget, key, getter, setter, language)
            new = getter()
            changed += int(new != old)
        if isinstance(widget, (QLineEdit, QTextEdit, QPlainTextEdit)):
            old = widget.placeholderText()
            _translate_property(widget, "placeholder", widget.placeholderText, widget.setPlaceholderText, language)
            changed += int(widget.placeholderText() != old)
        if isinstance(widget, QTabWidget):
            for index in range(widget.count()):
                old = widget.tabText(index)
                _translate_property(
                    widget, f"tab_{index}",
                    lambda i=index, w=widget: w.tabText(i),
                    lambda value, i=index, w=widget: w.setTabText(i, value),
                    language,
                )
                changed += int(widget.tabText(index) != old)
                old_tip = widget.tabToolTip(index)
                _translate_property(
                    widget, f"tab_tip_{index}",
                    lambda i=index, w=widget: w.tabToolTip(i),
                    lambda value, i=index, w=widget: w.setTabToolTip(i, value),
                    language,
                )
                changed += int(widget.tabToolTip(index) != old_tip)
        if isinstance(widget, QComboBox):
            for index in range(widget.count()):
                old = widget.itemText(index)
                _translate_property(
                    widget, f"combo_{index}",
                    lambda i=index, w=widget: w.itemText(i),
                    lambda value, i=index, w=widget: w.setItemText(i, value),
                    language,
                )
                changed += int(widget.itemText(index) != old)
        if isinstance(widget, QMenu):
            for index, action in enumerate(widget.actions()):
                if not isinstance(action, QAction):
                    continue
                for key, getter, setter in (
                    ("text", action.text, action.setText),
                    ("tooltip", action.toolTip, action.setToolTip),
                    ("status_tip", action.statusTip, action.setStatusTip),
                ):
                    old = getter()
                    _translate_property(action, f"action_{index}_{key}", getter, setter, language)
                    changed += int(getter() != old)
    return changed


def collect_untranslated_arabic(root=None) -> list[str]:
    """Return distinct visible Arabic UI strings that have no exact translation."""
    try:
        from PySide6.QtWidgets import QApplication, QWidget, QLabel, QAbstractButton, QGroupBox, QTabWidget, QComboBox
    except Exception:
        return []
    app = root if isinstance(root, QApplication) else QApplication.instance()
    if app is None:
        return []
    top_levels = list(app.topLevelWidgets()) if root is None or isinstance(root, QApplication) else [root]
    found: set[str] = set()
    for top in top_levels:
        widgets = [top] + list(top.findChildren(QWidget))
        for widget in widgets:
            if not widget.isVisible():
                continue
            values: list[str] = []
            if isinstance(widget, (QLabel, QAbstractButton)):
                values.append(widget.text())
            elif isinstance(widget, QGroupBox):
                values.append(widget.title())
            elif isinstance(widget, QTabWidget):
                values.extend(widget.tabText(i) for i in range(widget.count()))
            elif isinstance(widget, QComboBox):
                values.extend(widget.itemText(i) for i in range(widget.count()))
            for value in values:
                if re.search(r"[\u0600-\u06FF]", value or "") and translate_text(value, "en") == value:
                    found.add(value)
    return sorted(found)
