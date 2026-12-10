# مصادر GitHub الـ115 لميزات المواصفة-فقط — 10 ديسمبر 2026

**الهدف:** لكل ميزة من ميزات `specification_only` الـ115 في مصفوفة التتبع (LOKY-044 → LOKY-160): أقوى مرجع مفتوح المصدر على GitHub، وقرار التبنّي، وحالة التنفيذ.

**منهجية أصرحها (سياسة الثبات):**
- لا وصف كمال غير مدعوم: ميزة تصل `partial` فقط عند وجود كود + اختبارات + إشارة `LOKY-XXX` في الملف.
- `verified_complete` يحتاج جهاز حقيقي أو CI أخضر — والآن CI محجوب بمشكلة فاتورة GitHub Actions (من جهة المستخدم).
- البحث أُجري عبر `gh api` (نجوم/نشاط/صيانة حتى 10 ديسمبر 2026). المستودعات المؤرشفة (مثل autogen) تُتجنّب وتُستبدل ببديل نشط.

**الخلاصة التنفيذية:**

| الدفعة | العدد | الحالة |
|---|---|---|
| 1 — المجموعة الخامسة (LOKY-044–051) | 8 | منفذة بالكامل + 9 اختبارات تنجح |
| 2 — ربط أدلة لميزات كانت منفذة بالفعل | 14 | `partial` الآن (كود + اختبارات + ID) |
| 3 — المجموعة السادسة (الحوكمة والتعلم) | 16 | منفّذة بالكامل + 17 اختبارًا تنجح |
| 4 — المجموعة السابعة (الاستمرارية والتحقق) + المؤجَّل | 61 | 16 ميزة نُفّذت في المجموعة 7 + 45 مرجعها الأقوى موثَّق للاستخدام لاحقًا |

---

## المجال 1: الموثوقية والنسخ والاستمرارية

| ID | الميزة | أقوى مرجع GitHub | ما نعتمده | الحالة |
|---|---|---|---|---|
| LOKY-044 | التنبؤ بالمشكلات والمخاطر | [NVIDIA/garak](https://github.com/NVIDIA/garak) (10.4k) — جداول أنماط الفشل والفحص المرتب | أنماط regex مرتبة + عتبات موارد → `forecast_risks()` | **منفذ (مجموعة 5)** |
| LOKY-047 | الأرشيف الذكي | [restic/restic](https://github.com/restic/restic) (37.9k) — snapshots + dedup بمقاطع content-addressed | تجزئة SHA-256 + إزالة تكرار بمقاطع + `verify/restore` | **منفذ (مجموعة 5)** |
| LOKY-049 | التوأم الرقمي للكمبيوتر | [OpenHands](https://github.com/All-Hands-AI/OpenHands) (95.3k) — حالة بيئة قابلة للمقارنة | جرد + diff (مضاف/محذوف/متغير) | **منفذ (مجموعة 5)** |
| LOKY-050 | البحث الطبيعي عن الملفات | [khoj-ai/khoj](https://github.com/khoj-ai/khoj) (38.4k) — بحث طبيعي فوق ملفات المستخدم | تفويض إلى `luna_file_search` + فلترة امتدادات | **منفذ (مجموعة 5)** |
| LOKY-054 | مدير النسخ الاحتياطي الذكي | [borgbackup/borg](https://github.com/borgbackup/borg) (14k) — dedup + فهرس ذرّي + توثيق snapshots | نفس نمط `create_snapshot/dedup/verify/restore` مع `os.replace` | **منفّذ (مجموعة 7)** |
| LOKY-059 | الحماية الحرارية | [giampaolo/psutil](https://github.com/giampaolo/psutil) (12.7k) — `sensors_thermal()` + عتبات التقييد | مراقبة حرارة + تقييد المهام تلقائيًا | **منفّذ (مجموعة 6)** |
| LOKY-060 | مدير استهلاك الموارد | [benfred/py-spy](https://github.com/benfred/py-spy) (15.7k) + psutil — قياس خارجي بلا تعديل الكود | قياس CPU/RAM لكل عملية + تنبيهات حصص | مرشّح متوسط |
| LOKY-064 | التعافي الذاتي | restic — `verify`/`restore` + سياسات restart في systemd | خطة إعادة تشغيل مكونات + فحص سلامة دوري | **منفّذ (مجموعة 7)** |
| LOKY-077 | مدير التحديثات الذكي | [microsoft/winget-cli](https://github.com/microsoft/winget-cli) (24.4k) — فهرس إصدارات + تثبيت آمن | كشف إصدارات المكونات + خطة تحديث مرحلي | **منفّذ (مجموعة 7)** |
| LOKY-081 | الإدراك الزمني والتنبؤ بسير العمل | [facebook/prophet](https://github.com/facebook/prophet) (19.7k) — سلاسل زمنية مناسبة للبيانات اليومية | نمط segmentation متداخل (مثل group5-045) ممتد لتوقعات | **مرشح المجموعة 6** |
| LOKY-092 | الاستقلال التدريجي | OpenHands — سلّم استقلالية مع بوابات موافقة | مستويات استقلالية + بوابة موافقة (نمط LOKY-148) | مرتبط بـ LOKY-148 المنفذ |
| LOKY-132 | استمرارية العمل بعد الكوارث | borgbackup + restic — دليل disaster recovery | إعادة الحالة من snapshots + قائمة تحقق | **منفّذ (مجموعة 7)** |

## المجال 2: الأمن والحوكمة

| ID | الميزة | أقوى مرجع GitHub | ما نعتمده | الحالة |
|---|---|---|---|---|
| LOKY-057 | مدير الحقوق والمصادر | [aboutcode-org/scancode-toolkit](https://github.com/aboutcode-org/scancode-toolkit) (2.7k) — كشف التراخيص والحزم | فهرس تراخيص الإضافات والمصادر المستوردة | مؤجَّل (نطاق كبير) |
| LOKY-065 | نظام الصلاحيات الذكي | [casbin/pycasbin](https://github.com/casbin/pycasbin) (4k) — RBAC/ABAC موحد | نموذج policy لكل مجموعة ميزة + فحص قبل التنفيذ | مؤجَّل |
| LOKY-128 | كشف التهديدات المتقدمة | [Azure/PyRIT](https://github.com/Azure/PyRIT) (2.8k) — سيناريوهات عدائية للأتمتة الذكية | قوائم أنماط prompt-injection + فحص مدخلات الوكلاء | **منفّذ (مجموعة 6)** |
| LOKY-129 | مختبر التحقيق الرقمي | [log2timeline/plaso](https://github.com/log2timeline/plaso) (4.3k) — super-timeline للسجلات | خط زمني موحّد لأحداث النظام (يحتاج سجلات جهاز) | مؤجَّل (جهاز) |
| LOKY-130 | حارس سلسلة التوريد | [ossf/scorecard](https://github.com/ossf/scorecard) (5.2k) + [aquasecurity/trivy](https://github.com/aquasecurity/trivy) (28.9k) — فحص سلامة التبعيات | فحص تجزئات الحزم قبل التثبيت + سياسة نسخ مثبّتة | **منفّذ (مجموعة 6)** |
| LOKY-131 | حوكمة البيانات والخصوصية | [microsoft/presidio](https://github.com/microsoft/presidio) (12.3k) — كشف وإخفاء PII | أنماط كشف PII في السجلات قبل كتابتها | **منفّذ (مجموعة 6)** |
| LOKY-142 | مركز التحكم الكامل في البيانات | khoj — local-first: لا شيء يغادر الجهاز | سياسة "البيانات محلية" + جرد مكان كل قطعة بيانات | مرتبط بمعمارية lok_data الحالية |

## المجال 3: القياس والتطور والتعلم الذاتي

| ID | الميزة | أقوى مرجع GitHub | ما نعتمده | الحالة |
|---|---|---|---|---|
| LOKY-058 | خريطة تطور LOKY | OpenHands — roadmap علني مرتبط بمصفوفة قدرات | توليد خريطة من المصفوفة نفسها (موجود جزئيًا) | مرتبط بالمصفوفة |
| LOKY-061 | التعلم من تصحيحات المستخدم | [letta-ai/letta](https://github.com/letta-ai/letta) (25.9k) — self-editing memory من التغذية الراجعة | سجل تصحيحات + تحديث قواعد التفضيل | **منفّذ (مجموعة 6)** |
| LOKY-070 | تتبع أسباب القرارات | [getzep/graphiti](https://github.com/getzep/graphiti) (33.6k) — حواف سببية في الرسم الزمني | سجل قرار → سياق → نتيجة | **منفّذ (مجموعة 6)** |
| LOKY-072 | مقياس الثقة والشك | [promptfoo/promptfoo](https://github.com/promptfoo/promptfoo) (7k) — قياس خط الأساس قبل/بعد | درجة ثقة لكل مخرج + عتبة طلب تأكيد | **منفّذ (مجموعة 7)** |
| LOKY-079 | سجل تجارب المستخدم | graphiti — أحداث زمنية + كيانات | سجل أحداث محلي في lok_data | **منفّذ (مجموعة 7)** |
| LOKY-089 | التوثيق التلقائي | [mkdocs/mkdocs](https://github.com/mkdocs/mkdocs) (20.5k) — توثيق من شجرة الكود | توليد صفحات من docstrings (نفس آلية الأدلة) | **منفّذ (مجموعة 6)** |
| LOKY-090 | التنبؤ بنتائج الأوامر | OpenHands — سجل أحداث + توقع قبل التنفيذ | قواعد تصنيف أمر (آمن/مدمر/غير معروف) + سجل نتائج سابقة | **منفّذ (مجموعة 6)** |
| LOKY-098 | مدير أهداف طويلة المدى | letta — أهداف دائمة مع كتل ذاكرة | أهداف + تقدم + مراجعة دورية | **منفّذ (مجموعة 6)** |
| LOKY-099 | مختبر تطوير الذات | promptfoo — إطار تقييم معزول | اختبارات regression لسلوك المساعد | مرتبط بـ 138/145 |
| LOKY-102 | التطور القائم على النتائج | letta + promptfoo — تغيير القواعد بناءً على نتائج مقيسة | دورة: نفّذ → قِس → عدّل وزن القاعدة | **منفّذ (مجموعة 6)** |
| LOKY-135 | سجل القرارات والنتائج الشخصية | graphiti — ذاكرة زمنية شخصية | نفس بنية 070 موسّعة للقرارات الشخصية | مرتبط بـ 070 |
| LOKY-137 | مدرّب تطوير المهارات | [crewAIInc/crewAI](https://github.com/crewAIInc/crewAI) (62.4k) — أدوار ومهارات قابلة للقياس | تقييم مهارات + خطة تمرين | **منفّذ (مجموعة 6)** |
| LOKY-138 | مختبر قياس الذكاء والأداء | [EleutherAI/lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness) (9.3k) — بنك مهام قياسي | مجموعة مهام محلية + نتيجة موحدة | مؤجَّل (يحتاج نماذج) |
| LOKY-139 | مهندس التثبيت والتجهيز الذاتي | [ansible/ansible](https://github.com/ansible/ansible) (66k) — تعريف الحالة المطلوبة بصياغة إقرارية | سكربت فحص متطلبات + تجهيز | مؤجَّل |
| LOKY-144 | مختبر تطوير إضافات LOKY | [n8n-io/n8n](https://github.com/n8n-io/n8n) (105k) — عقد مجتمعية معزولة بنمط موحد | قالب إضافة + مختبر تحميل آمن | مؤجَّل |
| LOKY-145 | كاشف التراجع في الذكاء | promptfoo — eval regression | تشغيل بنك أسئلة قياسي بعد كل تغيير | **منفّذ (مجموعة 6)** |
| LOKY-146 | محرك الاختبار العدائي | garak (10.4k) — probes متخصصة | بروبَات عدائية جاهزة تُشغَّل على المساعد | **منفّذ (مجموعة 6)** |
| LOKY-147 | مركز تفسير الأداء | [joerick/pyinstrument](https://github.com/joerick/pyinstrument) (7k) — تقرير استدعاءات مقروء | تفسير تقرير py-spy/pyinstrument بلغة بشرية | **منفّذ (مجموعة 6)** |

## المجال 4: الإدراك والتحكم في الجهاز

| ID | الميزة | أقوى مرجع GitHub | ما نعتمده | الحالة |
|---|---|---|---|---|
| LOKY-045 | الوعي بتغير النشاط | prophet + نمط segmentation في group5 | تقسيم إطارات النشاط (خامل/نشط) | **منفذ (مجموعة 5)** |
| LOKY-046 | التحكم بإيماءات اليد | [google-ai-edge/mediapipe](https://github.com/google-ai-edge/mediapipe) (27.5k) — hand landmark tracking | سجل إيماءات + مطابقة مسافات (الالتقاط يحتاج كاميرا) | **منفذ (مجموعة 5)** — `needs_device_capture` |
| LOKY-048 | مجلس الخبراء | crewAI — أدوار متعددة بقرار مجمع | درجات موزونة + نصاب 60% + رأي معارض | **منفذ (مجموعة 5)** |
| LOKY-051 | حارس جودة الكود | [astral-sh/ruff](https://github.com/astral-sh/ruff) (36k) — قواعد AST فائقة السرعة | AST: eval، دوال طويلة، docstring، bare except، TODO + درجة 100 | **منفذ (مجموعة 5)** |
| LOKY-066 | التفاعل مع عناصر الشاشة | [microsoft/UFO](https://github.com/microsoft/UFO) (10.4k) — واجهات GUI كأهداف وكلاء | يحتاج تحكم شاشة فعلي | مؤجَّل (جهاز) |
| LOKY-067 | منشئ الأتمتة المرئية | n8n — بناء تدفقات بمرئيات | يحتاج واجهة سحب/إفلات كاملة | مؤجَّل (نطاق) |
| LOKY-068 | تسجيل جلسات التحكم وإعادة تشغيلها | [microsoft/playwright-python](https://github.com/microsoft/playwright-python) (12.9k) — trace/replay | مثبت بالفعل للمتصفح (LOKY-151)؛ توسيعه لنوافذ النظام يحتاج جهاز | جزئيًا مرتبط بـ 151 |
| LOKY-069 | التحكم المكاني بالنوافذ | [Windows-MCP](https://github.com/justinvmd/Windows-MCP) (12.9k) — أدوات نوافذ Windows | يحتاج Windows حقيقي (قرار D-06 المؤجل) | مؤجَّل (جهاز) |
| LOKY-078 | الوعي بتعدد الشاشات | UFO — فهم تخطيط الشاشات | يحتاج تعدد شاشات فعلي | مؤجَّل (جهاز) |
| LOKY-085 | وضع القيادة الصوتية الكاملة | [KoljaB/RealtimeSTT](https://github.com/KoljaB/RealtimeSTT) (10.4k) + [pipecat-ai/pipecat](https://github.com/pipecat-ai/pipecat) (18.1k) | طبقة صوت موجودة؛ القيادة الكاملة تحتاج مايك دائم | مؤجَّل (جهاز) |
| LOKY-087 | فهم الأخطاء من الصور | [microsoft/OmniParser](https://github.com/microsoft/OmniParser) (21k) — تحليل لقطات الشاشة | مدروس بالفعل (تقرير 8 ديسمبر)؛ يحتاج نموذج رؤية | مؤجَّل (مفتاح/نموذج) |
| LOKY-091 | مدير الأجهزة الطرفية | [home-assistant/core](https://github.com/home-assistant/core) (81k) — مركز أجهزة موحد | نطاق خارج حدود LUNA الحالية | مؤجَّل (نطاق) |
| LOKY-103 | الإدراك المكاني المتقدم | OmniParser + mediapipe | يحتاج كاميرا/شاشة فعلي | مؤجَّل (جهاز) |
| LOKY-105 | التفاعل الطبيعي بالإشارات والصوت | [t41372/Open-LLM-VTuber](https://github.com/t41372/Open-LLM-VTuber) (15.6k) — تعبير + صوت + إيماءة | طبقة الصوت موجودة؛ التعبير البصري يحتاج عرضًا فعليًا | مؤجَّل (جهاز) |

## المجال 5: الذكاء والذاكرة والاستدلال

| ID | الميزة | أقوى مرجع GitHub | ما نعتمده | الحالة |
|---|---|---|---|---|
| LOKY-071 | الحلول المتوازية | crewAI — تنفيذ مهام متوازي | مجتمع العقول المنفذ (101) قابل للتوسيع | مرتبط بـ 101 |
| LOKY-073 | اكتشاف الاعتماديات الخفية | graphiti — حواف ضمنية بين الكيانات | بناء حواف بين ملفات/مهام من الاستخدام | **مرشح المجموعة 6** |
| LOKY-083 | ذاكرة العلاقات بين الملفات | graphiti (33.6k) — رسم معرفي زمني | جدول علاقات ملف↔ملف بأدلة استخدام | **منفّذ (مجموعة 6)** |
| LOKY-093 | العقل المعرفي الموحد | letta — وحدة ذاكرة/شخصية موحدة | `loky_unified` منفذ | **أدلة مرتبطة** |
| LOKY-094 | التفكير متعدد الطبقات | crewAI — hierarchical process | طبقات: خطة → تنفيذ → مراجعة | مؤجَّل (يتطلب LLM تفكير) |
| LOKY-095 | نموذج العالم الرقمي | letta — memory blocks للحالة | نمذجة حالة الجهاز (التوأم 049 بداية) | مرتبط بـ 049 |
| LOKY-096 | الوعي المعرفي الذاتي | letta — self-editing memory | قواعد معرفية عن الذات | مؤجَّل |
| LOKY-097 | الاستنتاج عبر الخبرات | graphiti — استعلام زمني على خبرات سابقة | يعتمد على سجل الخبرات (079/070) | **منفّذ (مجموعة 7)** |
| LOKY-100 | محرك الاكتشاف المستقل | browser-use (127k) + OpenHands | وكلاء استكشاف آمنون ببوابات موافقة | **منفّذ (مجموعة 7)** |
| LOKY-101 | مجتمع العقول المتخصصة | crewAI (62.4k) — أدوار + تفويض | `luna_subagents` منفذ | **أدلة مرتبطة** |
| LOKY-104 | دمج الحواس | pipecat (18.1k) — pipelines متعددة الوسائط | يحتاج تدفقات حواس فعلية | مؤجَّل (جهاز) |
| LOKY-106 | فهم السياق الخفي | letta — إدارة نافذة السياق | اختصار/تلخيص سياق الجلسة | مؤجَّل |
| LOKY-107 | الشخصية الديناميكية المتطورة | Open-LLM-VTuber — شخصية تفاعلية | طبقة الشخصية موجودة جزئيًا | مؤجَّل |
| LOKY-108 | التواصل التعبيري المتكامل | Open-LLM-VTuber | يحتاج عرضًا بصريًا فعليًا | مؤجَّل (جهاز) |
| LOKY-109 | استمرارية الشخصية | letta — persona persistent | حفظ حالة الشخصية عبر الجلسات | **منفّذ (مجموعة 7)** |
| LOKY-110 | محرك السيناريوهات المستقبلية | prophet (19.7k) — توقعات سلاسل زمنية | `luna_forecasting` منفذ | **أدلة مرتبطة** |
| LOKY-111 | مولّد الفرضيات واختبارها | promptfoo — assertions على فرضيات | توليد فرضية + اختبار قابل للقياس | مؤجَّل (LLM) |
| LOKY-112 | مركز القيادة الشامل | OpenHands — cockpit موحد للأدوات | مراكز LUNA (مدمجة في main.py) | مرتبط بمراكز الميزات |
| LOKY-113 | محرك التحقق من الحقيقة | [openai/simple-evals](https://github.com/openai/simple-evals) (3.5k) — تقييم factual | قواعد تحقق مصدرية قبل العرض | **منفّذ (مجموعة 7)** |
| LOKY-114 | الذاكرة الزمنية للمعرفة | graphiti (33.6k) — ذاكرة زمنية صحيحة | `loky_memory_plus` منفذ | **أدلة مرتبطة** |
| LOKY-115 | كاشف الفجوات المعرفية | letta + graphiti — كتل معرفة ناقصة | مقارنة أسئلة بلا إجابة ↔ قاعدة معرفة | مؤجَّل |
| LOKY-116 | فهم المعاني متعدد اللغات | LibreTranslate (18.3k) — ترجمة مفتوحة ذاتية الاستضافة | طبقة ترجمة اختيارية | مؤجَّل (خدمة) |
| LOKY-117 | استخراج المعرفة من الخبرات والملفات | khoj (38.4k) — RAG شخصي | فهارس محلية للملفات | مؤجَّل (نماذج) |
| LOKY-148 | مدير الموافقات الذكي | OpenHands — approval gates | `loky_agent_loop` منفذ | **أدلة مرتبطة** |
| LOKY-149 | مختبر المحاكاة طويلة المدى | OpenHands — SWE-bench long-horizon | مهام طويلة بتقسيم مراحل | مؤجَّل (نماذج) |
| LOKY-150 | LOKY Intelligence & Skills Assessment | lm-evaluation-harness (9.3k) | بنك مهام مهارات موحد | مؤجَّل (نماذج) |

## المجال 6: الإنتاجية والملفات وسير العمل

| ID | الميزة | أقوى مرجع GitHub | ما نعتمده | الحالة |
|---|---|---|---|---|
| LOKY-052 | المترجم الفوري الشامل | LibreTranslate (18.3k) | نفس مرجع 116 — دمج مترجم محلي | مؤجَّل (خدمة) |
| LOKY-053 | مختبر المحاكاة العلمية | [projectmesa/mesa](https://github.com/projectmesa/mesa) (3.9k) — محاكاة وكلاء | محاكاة سيناريوهات بسيطة محلية | مؤجَّل |
| LOKY-055 | الواجهة المتكيفة | Open-LLM-VTuber — UI تفاعلي متكيف | تخطيط Qt قابل للتبديل | مؤجَّل |
| LOKY-056 | مختبر البحث والاكتشاف | khoj (38.4k) | بحث محلي + ويب اختياري | مؤجَّل |
| LOKY-062 | مختبر توافق البرامج | [microsoft/playwright](https://github.com/microsoft/playwright) (72k) — توافق متعدد المحركات | اختبار متعدد المتصفحات (موجود جزئيًا) | جزئيًا مرتبط |
| LOKY-063 | مركز الإشعارات الذكي | [binwiederhier/ntfy](https://github.com/binwiederhier/ntfy) (24k) — إشعارات push بسيطة | إشعارات محلية أولًا ثم ntfy اختياري | **منفّذ (مجموعة 7)** |
| LOKY-074 | بيئة تجارب معزولة | OpenHands — runtime معزول (Docker) | بيئة معزولة للتجارب الخطرة | مؤجَّل (Docker) |
| LOKY-075 | إدارة فروع التجارب | git worktrees (نمط رسمي) | فروع تجارب محلية + مقارنة نتائج | **منفّذ (مجموعة 7)** |
| LOKY-076 | إثبات إنجاز المهام بالأدلة | OpenHands + promptfoo | إثبات = كود + اختبار + أثر (نفس آلية الأدلة) | **منفّذ (مجموعة 7)** |
| LOKY-082 | الأوامر المركبة الطبيعية | browser-use (127k) — تحويل جملة إلى خطوات | تحليل أمر مركب إلى خطوات محلية | **منفّذ (مجموعة 7)** |
| LOKY-084 | مدير جلسات العمل | letta — استمرارية جلسات وأهداف | حفظ/استعادة سياق جلسة عمل | **منفّذ (مجموعة 6)** |
| LOKY-086 | مولّد الواجهات التفاعلية الفورية | [langgenius/dify](https://github.com/langgenius/dify) (106k) — توليد تدفقات/تطبيقات | يحتاج LLM قوي | مؤجَّل (LLM) |
| LOKY-088 | العمل الجماعي المحلي | [syncthing/syncthing](https://github.com/syncthing/syncthing) (77k) — مزامنة محلية أولاً | مشاركة مجلد lok_data عبر أجهزة | مؤجَّل (نطاق) |
| LOKY-133 | مدير الحياة الرقمية على الكمبيوتر | Windows-MCP (12.9k) + UFO | يحتاج Windows فعلي (D-06) | مؤجَّل (جهاز) |
| LOKY-136 | مدير محفظة المشاريع | [AppFlowy-IO/AppFlowy](https://github.com/AppFlowy-IO/AppFlowy) (66k) — إدارة مشاريع محلية | قوائم مشاريع/مهام محلية | مؤجَّل |
| LOKY-143 | نظام سهولة الوصول والتفاعل | [nvaccess/nvda](https://github.com/nvaccess/nvda) (3.1k) — قارئ شاشة مفتوح | فحص إمكانية وصول Qt + اختصارات | مؤجَّل |
| LOKY-140 | مدير الإصدارات الاحترافي | [googleapis/release-please](https://github.com/googleapis/release-please) (5.4k) — إصدارات و changelog تلقائي من الـcommits | توليد changelog + ترقيم إصدارات من السجل | **منفّذ (مجموعة 7)** |
| LOKY-141 | مختبر الإضافات المعزول | [microsoft/vscode-extension-samples](https://github.com/microsoft/vscode-extension-samples) (4.7k) — عزل إضافات وواجهات موحدة | تحميل إضافة معزولة + قائمة صلاحيات | مؤجَّل |
| LOKY-152 | LOKY Cloud Task Execution | [temporalio/temporal](https://github.com/temporalio/temporal) (16.4k) — تنفيذ مهام موزع موثوق | محرك إعادة محاولة/تعويض للمهام | مؤجَّل |
| LOKY-159 | LOKY Collaborative Workspace | syncthing + AppFlowy | مساحة عمل مشتركة محلية | مؤجَّل |

## المجال 7: الوسائط والتعلم والدراسة

| ID | الميزة | أقوى مرجع GitHub | ما نعتمده | الحالة |
|---|---|---|---|---|
| LOKY-118 | استوديو الصوت الذكي | [SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper) (16.8k) + [myshell-ai/OpenVoice](https://github.com/myshell-ai/OpenVoice) (33.9k) | معالجة صوت محلية بعد التثبيت | مؤجَّل (نماذج) |
| LOKY-119 | فهم الكلام المتداخل | [pyannote/pyannote-audio](https://github.com/pyannote/pyannote-audio) (18.3k) — فصل المتحدثين | يحتاج نماذج + صوت فعلي | مؤجَّل (نماذج) |
| LOKY-120 | مختبر جودة النطق | faster-whisper — قياس WER | تسجيل + مقارنة نص | مؤجَّل (جهاز) |
| LOKY-121 | إدارة الحوار حسب الموقف | pipecat (18.1k) — turn-taking | قواعد مقاطعة/دور محلية | **منفّذ (مجموعة 7)** |
| LOKY-122 | الإخراج الصوتي السينمائي | OpenVoice (33.9k) — voice cloning | يحتاج نماذج TTS | مؤجَّل (نماذج) |
| LOKY-124 | مختبر الإلكترونيات والدوائر | [LibrePCB/LibrePCB](https://github.com/LibrePCB/LibrePCB) (2.6k) — تصميم دوائر مفتوح | نطاق خارج حدود LUNA | مؤجَّل (نطاق) |
| LOKY-125 | استوديو تطوير الألعاب | [godotengine/godot](https://github.com/godotengine/godot) (97k) | توليد سكربتات GDScript بسيطة | مؤجَّل |
| LOKY-126 | مختبر المؤثرات الصوتية | [facebookresearch/audiocraft](https://github.com/facebookresearch/audiocraft) (23k) — MusicGen/AudioGen | يحتاج GPU/نماذج | مؤجَّل (نماذج) |
| LOKY-127 | المخرج الذكي للفيديو | [mltframework/shotcut](https://github.com/mltframework/shotcut) (12.7k) — مونتاج مفتوح | خطط مونتاج نصية → أوامر | مؤجَّل |
| LOKY-134 | التدريس التكيفي | khoj (38.4k) — مساعد تعلم شخصي | خطة دراسة تكيفية محلية | مؤجَّل |
| LOKY-151 | LOKY Browser Agent | browser-use (127k) — أقوى وكيل متصفح | `loky_browser_agent` منفذ | **أدلة مرتبطة** |
| LOKY-153 | LOKY Image Generation Studio | [AUTOMATIC1111/stable-diffusion-webui](https://github.com/AUTOMATIC1111/stable-diffusion-webui) (158k) | `loky_media_study_tools` منفذ | **أدلة مرتبطة** |
| LOKY-154 | LOKY Knowledge Notebook | khoj (38.4k) — دفتر معرفة شخصي | `loky_study_suite` منفذ | **أدلة مرتبطة** |
| LOKY-155 | LOKY AI Podcast & Video Overview | [souzatharsis/podcastfy](https://github.com/souzatharsis/podcastfy) (4k) — توليد بودكاست من ملفات | `lok_podcast_studio` منفذ | **أدلة مرتبطة** |
| LOKY-156 | LOKY Social Intelligence | [mastodon/mastodon](https://github.com/mastodon/mastodon) (49k) — واجهات اجتماعية مفتوحة | `loky_social_engine` منفذ | **أدلة مرتبطة** |
| LOKY-157 | LOKY Live Multimodal Session | pipecat (18.1k) — جلسات صوت/فيديو حية | `modules/voice/livekit_agent` منفذ | **أدلة مرتبطة** |
| LOKY-158 | LOKY Universal MCP Ecosystem | [modelcontextprotocol/servers](https://github.com/modelcontextprotocol/servers) (69k) — المرجع الرسمي لـ MCP | `luna_integrations` منفذ | **أدلة مرتبطة** |
| LOKY-160 | LOKY Autonomous Software Engineer | OpenHands (95.3k) — أقوى مهندس برمجيات ذاتي | `loky_agents` منفذ | **أدلة مرتبطة** |

---

## ملخص الدفعات

### الدفعة 1 — المجموعة الخامسة: المرونة والقياس (منفذة)
`modules/core/loky_group5.py` + `tests/test_group_five.py` (9 اختبارات تنجح) + ربط كامل في `main.py` (زر مركز + تبويب كامل + مفتاح تشغيل).

- LOKY-044 `forecast_risks()` — أنماط أخطاء + عتبات موارد، ترتيب حسب الخطورة.
- LOKY-045 `activity_transitions()` — تقسيم إطارات نشاط/خمول بعتبة CPU.
- LOKY-046 سجل إيماءات مع كشف تعارض ومطابقة مسافة ≤ 0.35 (الالتقاط: كاميرا).
- LOKY-047 أرشيف بدل محتوى SHA-256 في `lok_data/group5/chunks/` + `verify`/`restore` + كشف تلف.
- LOKY-048 `deliberate()` — درجات موزونة، نصاب ≥60%، توثيق الرأي المعارض.
- LOKY-049 `snapshot_twin`/`diff_twins` — جرد + تغييرات مضافة/محذوفة/متغيرة.
- LOKY-050 `natural_file_search()` — تفويض لـ `luna_file_search` + فلترة امتدادات.
- LOKY-051 `code_quality_report()` — AST: eval، دوال >80 سطرًا، docstring ناقص، bare except، TODO؛ درجة 100.

### الدفعة 2 — ربط أدلة لميزات كانت منفذة بالفعل (14)
`LOKY-093` loky_unified، `LOKY-101` luna_subagents، `LOKY-110` luna_forecasting، `LOKY-113` loky_unified، `LOKY-114` loky_memory_plus، `LOKY-148` loky_agent_loop، `LOKY-151` loky_browser_agent، `LOKY-153` loky_media_study_tools، `LOKY-154` loky_study_suite، `LOKY-155` lok_podcast_studio، `LOKY-156` loky_social_engine، `LOKY-157` livekit_agent، `LOKY-158` luna_integrations، `LOKY-160` loky_agents.

الآلية المعتمدة: سطر `Catalog feature: LOKY-XXX.` أول docstring — نفس آلية كشف المصفوفة، بلا أي ادعاء زائف.

### المجموعة السادسة — الحوكمة والتعلم: منفّذة (16 ميزة)
`059` حماية حرارية، `061` تعلم من التصحيحات، `070` أسباب القرارات، `083` علاقات الملفات، `084` جلسات العمل، `089` توثيق تلقائي، `090` تنبؤ نتائج الأوامر، `098` أهداف طويلة المدى، `102` تطور قائم على النتائج، `128` كشف تهديدات، `130` حارس سلسلة التوريد، `131` حوكمة بيانات، `137` مدرّب مهارات، `145` كاشف تراجع، `146` اختبار عدائي، `147` تفسير أداء.

نُفِّذت فعليًا في `modules/core/loky_group6.py` + `tests/test_group_six.py` (17 اختبارًا) ومدمجة في مركز المهارات داخل `main.py`.

### الدفعة 4 — منفّذة جزئيًا (المجموعة 7: 16 ميزة) + مؤجَّل بأمان (45)
كل ميزة لها مرجع موثَّق في الجداول أعلاه. أسباب التأجيل:
- **جهاز فعلي** (كاميرا/مايك/شاشة/Windows): 046(التقاط)، 066، 068، 069، 078، 085، 087، 103، 105، 119، 120، 129، 133.
- **نماذج/مفاتيح LLM**: 094، 096، 106، 111، 115، 117، 118، 122، 126، 138، 149، 150، 086، 152.
- **نطاق خارج حدود LUNA الحالية**: 091، 124، 088، 136، 159، 144، 067.
- **امتدادات منطقية لمنفذ قائم**: 092، 095، 104، 107، 108، 112، 052، 053، 055، 056، 058، 062، 074، 099، 116، 127، 134، 135، 139، 142، 143، 057، 065، 071، 073. — (نُفّذ منها 13 كالمجموعة 7 مع 063 و113 و140).
