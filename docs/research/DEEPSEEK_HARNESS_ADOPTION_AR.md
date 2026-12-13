# تكييف DeepSeek Harness داخل VEIO

**تاريخ المراجعة:** 11 ديسمبر 2026  
**المصدر:** https://github.com/deepseek-ai/deepseek-harness  
**النسخة التي تمت مراجعتها:** 741a7ae1a55f760398cf93ae3fd9dbd97cb07e90  
**الترخيص upstream:** MIT  
**حالة المصدر:** Developer Preview؛ واجهاته قد تتغير، والمشروع يصرّح بأنه لم يخضع لتدقيق أمني رسمي.

## قرار الدمج

لم يتم نسخ Runtime الخاص بـDeepSeek Harness أو إدخال Cordis/Node/Electron إلى VEIO. تم تكييف عقود وأفكار محددة في Python لتعمل مع PySide6 وToolAgent الحاليين، مع الحفاظ على بوابة موافقات VEIO، ومزودات النماذج، وصوت LUNA، والأفاتار، ومركز الدراسة.

لا يعني وجود ميزة في Harness أنها مكتملة أو آمنة تلقائيًا؛ خصوصًا أن CUA وبعض مزودات Browser Use والـbundles اختيارية وتجريبية، وأن توثيق Sandbox يذكر حالات إنفاذ جزئي.

## أنظمة VEIO الموجودة التي يجب الحفاظ عليها

أظهر الفحص التفصيلي بعد بدء الدمج أن VEIO لديه بالفعل بنية إضافات قوية لا ينبغي استبدالها بمحاولة نقل Harness حرفيًا:

- `modules/core/loky_plugin_runtime.py`: تشغيل إضافات Python اختيارية داخل Eryx/WebAssembly بدل استيرادها داخل عملية VEIO؛ لا يمنحها وصولًا افتراضيًا للشبكة أو مجلدات المضيف أو البيئة أو أسرار التطبيق، مع حدود للحجم والوقت والذاكرة.
- `modules/core/loky_plugin_signatures.py`: التحقق من حزم الإضافات الموقعة عبر Sigstore وربط هوية التوقيع بمستودع GitHub وملف Workflow ومرجع Tag محدد.
- `modules/core/loky_extensions.py`: معاينة وفحص وتثبيت وتحديث وإزالة المهارات، وإدارة تعريفات MCP وOAuth.
- `modules/ui/veio_extensions_center.py`: متجر وواجهات اكتشاف وإدارة المهارات وMCP وإضافات Python الموقعة، مع تشغيل الأعمال الخلفية عبر QThread.
- `modules/core/loky_windows_native.py` مع `main.py`: تحكم Windows أصلي عبر UI Automation: اكتشاف النوافذ، شجرة عناصر محدودة، تركيز، نقر، كتابة، تفعيل وتصغير/تكبير/استعادة. الأفعال المعدّلة تحتاج موافقة `app_control` عند نقطة التنفيذ، وحقول كلمة المرور محجوبة، وكتابة النص تعيد حالة تحقق `verified/mismatch/unavailable`.
- `modules/core/loky_computer_agent.py`: تحكم مرئي عبر PyAutoGUI/MSS مع حدود إحداثيات الشاشات المتعددة ووسيلة إيقاف طارئة وسجل جلسات ومراجعة قبل إعادة تشغيل الأفعال الآمنة.

هذه أنظمة VEIO موجودة لا ينبغي استبدالها بنسخ أخرى. في Windows يملك VEIO أصلًا تحكمًا أصليًا متكاملًا أكثر من مجرد CUA تجريبي؛ ما يستحق الاستلهام من Harness هو هوية التطبيق/النافذة المستقرة، ومزودو التحكم المتعددون، وربط الموافقات بالتطبيق المحدد، وليس إعادة كتابة click/type. ومع ذلك، Eryx/WASM ليس Sandbox عامًا لعمليات Windows ولا يثبت وحده عزل الكمبيوتر بالكامل.

## ما تم دمجه في الكود

| مجال Harness | تطبيق VEIO | أثر التغيير |
|---|---|---|
| Tool Registry والعقود | **modules/core/veio_tool_registry.py** | سجل أدوات هرمي، ونطاقات، وShadowing، وتسجيل قابل للإزالة، وقيود allow/deny، والتحقق من مخططات JSON للمدخلات والمخرجات، وحدود حجم وبيانات JSON، وتسلسل الأدوات غير الآمنة للتوازي |
| تكامل Agent Loop | **modules/core/loky_agent_loop.py** | تكييف أدوات VEIO القديمة عبر Legacy Adapter، ورفض مفاتيح المعاملات غير المعلنة، والتحقق من JSON قبل التنفيذ؛ كل التنفيذ يمر عبر registry مع قفل وأحداث lifecycle، مع الحفاظ على هوية نفس كائن المعاملات حتى تظل موافقة VEIO مرتبطة بالفعل نفسه وتُرفض إذا عدّل handler الهدف بعد الموافقة |
| سجل دورة حياة Agent | **modules/core/agent_task_lifecycle.py** | سجل SQLite اختياري قائم على أحداث متتابعة مع Hash Chain، واستعادة الحالات بعد انقطاع التطبيق، وتسجيل حالة الموافقات والتقدم والتحقق |
| سجل أحداث المحادثة | **modules/core/veio_session_event_store.py** | سجل SQLite ملحق فقط لأحداث إنشاء/تعديل/حذف الجلسة، وإلحاق الرسائل وتعديلها، وترتيب الجلسات وتحديد النشطة؛ مع Replay وHash Chain وكشف العبث |
| Background Job Registry | **modules/core/veio_background_jobs.py** | تشغيل خلفي مستقل، وملكية مرتبطة بجلسة المحادثة، وحدود تزامن لكل مالك، وذاكرة مخرجات محدودة، وقراءة offset، وقراءة مراقب غير مستهلكة، وانتظار بمهلة، وإلغاء تعاوني، وتسوية first-wins، ومستمعو أحداث اكتمال معزولون عن مخرجات المهمة |
| ربط Jobs والجدولة بالوكيل | **main.py** | أدوات `job_output/list/kill` لكل جلسة، مع pytest بالخلفية ومخرجات 4KiB وإلغاء تعاوني وإشعار اكتمال إلى جلسة المالك عبر Qt دون كشف المخرجات تلقائيًا. أضيفت كذلك أدوات `create_reminder` و`create_recurring_reminder` و`list_reminders` و`pause/resume/run_reminder_now/cancel_reminder`؛ مع تقييد القراءة والتعديل بملكية Session |
| تحسين محرك التذكيرات والإشعارات | **modules/learning/proactive_engine.py** و**main.py** | دعم IANA وDST وCron وRFC 5545 RRULE مع DTSTART ثابت وCOUNT/UNTIL وخصائص allowlist؛ التنفيذ الفوري دون تغيير الموعد التالي؛ التوجيه إلى Session المنشأ؛ ترتيب القائمة حسب UTC؛ coalesce-one للتذكيرات الفائتة؛ وكل لمس لـQSystemTrayIcon ورسائل المحادثة ينتقل عبر Qt Slots إلى الخيط الرئيسي |
| تفعيل السجلات والـJobs والتذكيرات | **main.py** و**modules/learning/proactive_engine.py** | chat_history.json يظل النسخة التوافقية الأساسية، وسجل SQLite يزامن بعد الحفظ الذري. Jobs تعمل داخل العملية ولا تستعاد بعد الإغلاق؛ التذكيرات تستمر في reminders.json، وتحفظ target_session_id عند الإنشاء، وتعود إلى نفس محادثة المالك عند الموعد حتى لو كانت محادثة أخرى مفتوحة، مع `tzdata` اختيارية على Windows |
| اختبارات جديدة | **tests/test_veio_tool_registry.py** و**tests/test_agent_task_lifecycle_persistence.py** و**tests/test_veio_session_event_store.py** و**tests/test_veio_background_jobs.py** و**tests/test_proactive_engine.py** | تغطي عقود الأدوات، والمهام والجلسات، وخصوصية Jobs، وملكية التذكيرات وأدوات الوكيل، والانتظار والإلغاء وإشعارات الاكتمال، وحدود المخرجات، واستعادة التذكيرات، وIANA/DST وRRULE COUNT/DTSTART ورفض الخصائص غير المدعومة، وترتيب UTC وcoalesce-one، وتنفيذ طلب Tray من خيط خلفي على خيط Qt الصحيح؛ 18 اختبار Jobs و38 اختبار Reminder حاليًا |

### حدود السجل الدائم

السجل يحفظ بيانات تشغيلية فقط: رقم المهمة، النمط، المرحلة، عدادات التقدم والموافقات، وملخص التحقق ونوع الخطأ. لا يحفظ نص المستخدم، أو معاملات الأدوات، أو الصور، أو النص المقروء من الشاشة.

حماية append-only وHash Chain وسيلة كشف أخطاء وتعديلات اعتيادية، وليست توقيعًا بمفتاح مستقل أو تشفيرًا للقرص. شخص يملك صلاحية تعديل قاعدة البيانات يستطيع نظريًا إعادة كتابة القاعدة وسلسلتها؛ لذلك لا نسميها سجلًا مقاومًا للمهاجمين أو نظام تدقيق أمنيًا معتمدًا.

سجل المحادثات يحتوي نص الرسائل نفسه مثل ملف JSON القديم، ولا يضيف تشفيرًا للبيانات عند التخزين. ملف JSON يُكتب ذريًا أولًا ويظل المصدر التوافقي الأساسي؛ سجل SQLite يُزامَن بعده حتى لا تجعل مشكلة في سجل الأحداث نسخة أحدث من ملف المحادثات. لذلك هذه مرحلة انتقالية آمنة نسبيًا وليست نقلًا كاملًا لمصدر الحقيقة إلى event sourcing.

## ما لم يتم استبداله بعد

| المجال الأقوى في Harness | حالة VEIO الحالية | ما يلزم قبل إعلان الاستبدال |
|---|---|---|
| Full Session Event Sourcing | يوجد سجل SQLite لأحداث إنشاء الجلسة وحذفها وإلحاق الرسائل وتعديلها وترتيب الجلسات مع Replay وHash Chain؛ لكن `chat_history.json` يظل المصدر التوافقي الأساسي، ولم تُسجل كل أحداث turn/tool/fork/resume بعد | نقل ملكية الحالة تدريجيًا إلى event store بعد اختبارات بيانات حقيقية، وإضافة أحداث turn/tool/cancellation/compaction/fork/resume مع ترحيل قابل للرجوع |
| Plugin Transactions | VEIO لديه بالفعل Runtime اختياري داخل Eryx/WASM لا يستورد كود الإضافة في Python host، ومعاينة وفحصًا وتثبيتًا ذريًا عبر staging، وتعطيلًا افتراضيًا للإضافات الجديدة، وموافقة مرتبطة ببصمة الكود والمدخلات، وإزالة وتوقيعًا عبر Sigstore؛ كما أن مركز الإضافات يدير Skills وMCP وPython plugins | لا نعيد بناء هذا النظام ولا نستبدله. التحسين المحتمل هو Resolver لتبعيات الحزم وإدارة Profiles/Locks وتوافق الإصدارات وتجربة rollback أوسع على مستوى مجموعة إضافات كاملة |
| CUA provider registry and app identity | VEIO لديه بالفعل تحكم UIA أصليًا موصولًا في `main.py` عبر `screen_*`، مع `app_control`، وحجب حقول كلمة المرور، والتحقق من الكتابة، إضافة إلى ComputerAgent متعدد الشاشات | لا نكرر محرك التحكم. نطوّر مزودًا/هوية مستقرة للتطبيق والنافذة، وموافقات مرتبطة بالهوية، وإدارة موارد Session، ومزودات cross-platform؛ مع عدم إضعاف بوابة VEIO الحالية |
| Background Jobs | أضيف `AgentJobRegistry` بملكية per-chat-session و`job_output/list/kill` وربط pytest بالخلفية، ويضيف إشعار اكتمال إلى سجل محادثة المالك؛ لكنه in-process فقط، ولا يوقظ نموذج المحادثة تلقائيًا ولا يستعيد العمليات بعد restart | توسيع Producers لمهام طويلة أخرى، وإضافة wake-up اختياري للوكيل عند الحاجة، وبناء backend دائم فقط للمهام التي يمكن استئنافها بأمان؛ لا نحاول إعادة تشغيل عمليات قد تكون نفذت آثارًا جانبية |
| Schedule | `ProactiveEngine` يحفظ one-shot وinterval وdaily وweekdays وweekly وCron وRFC 5545 RRULE داخل `reminders.json`، مع pause/resume وIANA/DST وDTSTART ثابت وCOUNT/UNTIL؛ ويدعم `run_reminder_now` وتوجيه الإشعار إلى Session المنشأ، وقائمة مرتبة حسب UTC. يستطيع الوكيل إنشاء وإدارة التذكيرات من خلال أدوات مملوكة للجلسة؛ والتذكيرات الفائتة تُجمع في إشعار واحد لكل قاعدة متكررة | ما يزال المطلوب واجهة بصرية موحدة لإدارة المهام المجدولة وسياسات catch-up بديلة قابلة للاختيار؛ الوضع الحالي coalesce-one. الاعتمادات `croniter` و`python-dateutil` و`tzdata` اختيارية |
| Agent Teams and Delegation Providers | VEIO لديه مجلس مراجعة ووكلاء متخصصين وSubagent manager محدود؛ لا يوجد حتى الآن نفس اتساع مزودي الأبناء الخارجيين ولوحة Team مشتركة | Provider registry للأبناء، fork من تاريخ الجلسة، رسائل وإيقاف واكتشاف الأبناء، ولوحة مهام مشتركة مع اعتماديات |
| Process Sandbox | تجهيز `.wsb` في VEIO لا يشغّل Sandbox ولا يفرض وحده عزل عمليات التطبيق | Backend حقيقي للعمليات على Windows أولًا، وإنفاذ قابل للقياس، وفشل مغلق عند تعذر العزل؛ لا تُسمى إضافة WASM أو تجهيز ملف .wsb عزلًا عامًا |
| Browser Provider lifecycle | Playwright adapter موجود؛ PR #202 **مدمج في `main` بتاريخ 2026-12-13** ويضيف BrowserSessionRegistry بملف Chromium مستقل لكل محادثة، وإغلاقًا عند حذفها وعند خروج التطبيق | المتبقي: تشغيل Playwright/Chromium على Windows واختبار فصل الجلسات وتبديل المزودات فعليًا وفق [runbook القبول](../plans/BROWSER_SESSION_LIFECYCLE_WINDOWS_ACCEPTANCE_AR.md)؛ لا يُعد اختبار الجهاز منتهيًا بعد |
| Profile and bundle composition | لدى VEIO متجر وإدارة Skills وMCP وWASM plugins موقعة وتثبيت مرحلي؛ لا نعيد بناء دورة الإضافة الأساسية | ما يزال مجالًا لتحسين Profiles/lockfiles وحل تبعيات الحزم وتوافق نسخ مجموعة إضافات وتراجع ذري لمجموعة كاملة |

لا يتم الادعاء بأن المجالات غير المكتملة قد تم استبدالها بمجرد إضافة أسماء أو واجهات لها. وبالأخص لا يتم إنشاء Sandbox شكلي أو السماح بتشغيل كود غير موثوق تحت اسم العزل.

## نتيجة التحقق

دُفعت Tool Registry وSession Event Store وBackground Jobs وأدواتها، ومحرك الجدولة وRRULE وIANA وDST وrun-now وتوجيه كل تذكير إلى جلسة المنشأ وأدوات الجدولة داخل الوكيل إلى `main`. ملف `main.py` خضع لإزالة النسخ المتداخلة، والتحقق البنيوي يؤكد وجود نسخة واحدة من runtime والـHUD وجسور الإشعارات وأدوات الوكيل. وصل عدد اختبارات `test_veio_background_jobs.py` إلى 18، وعدد اختبارات `test_proactive_engine.py` إلى 38.

آخر تشغيل GitHub Actions مفحوص هو **48825340660**؛ وظيفتا Ubuntu وWindows انتهتا قبل تخصيص أي Runner (`runner_id=0` و`steps=[]`)، وبناء Windows تم تخطيه. لا توجد نتيجة تنفيذية للاختبارات أو البناء حتى الآن؛ فشل تخصيص Runner لا يثبت نجاح الكود أو فشله. جرت إعادة محاولات سابقة بطلب ناجح، لكنها انتهت بنفس العائق.

## الخطوة الهندسية التالية

1. توسيع Job Producers إلى مهام طويلة أخرى، ثم إضافة إشعار اكتمال داخل واجهة VEIO دون polling.
2. إكمال Schedule بسياسة catch-up موثقة وتسليم الإشعارات إلى Session محددة مع إدارة عامة للمهام المجدولة.
3. استكمال Event Sourcing لأحداث turn/tool/fork/resume ونقل ملكية الحالة تدريجيًا من JSON. *(تحديث 2026-12-13: أحداث turn/tool/fork أصبحت تُسجل حيًا في الدفتر عبر `record()` — أحداث journal-only لا تمس الإسقاط؛ راجع [خطة إغلاق القدرات](../plans/LUNA_CAPABILITY_CLOSEOUT_PLAN_AR.md) سجل المرحلة 2. نقل الملكية الكامل من JSON ما زال معلقًا.)*
4. بناء Sandbox حقيقي لعمليات Windows مع إثبات إنفاذ الحدود قبل ربطه بالوكيل.
5. تطوير هوية التطبيق/النافذة ومزودي CUA دون استبدال محرك UIA الموجود.

## مراجع المصدر

- Harness README: https://github.com/deepseek-ai/deepseek-harness
- Harness packages: https://github.com/deepseek-ai/deepseek-harness/tree/master/packages
- Tool execution contracts: https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/tools.md
- Agent loop: https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/core/agent-loop/README.md
- Approval lifecycle: https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/approval.md
- Sandbox semantics and limitations: https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/sandbox.md
- Computer Use: https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/computer-use.md
- Safety notice: https://github.com/deepseek-ai/deepseek-harness/blob/master/SAFETY.md


## تحديث تنفيذ Browser Provider lifecycle — 13 ديسمبر 2026

أُضيف التنفيذ المقترح في PR #202 على فرع `vibe/deepseek-browser-session-lifecycle`:
- إنشاء وكيل ومتصفح Playwright عند أول استخدام لكل جلسة محادثة، بدل كائن متصفح واحد مشترك.
- اسم مجلد Chromium مشتق من SHA-256 لمعرف الجلسة، مع رفض المعرفات غير الصالحة ومسارات الجذر الرمزية.
- حذف جلسة المحادثة يغلق متصفحها ويحذف ملفها بعد توقف عامل Playwright؛ وعند خروج VEIO يتم إغلاق المتصفحات مع الاحتفاظ بملفات الجلسات للمرة التالية.
- إذا تجاوز عامل Playwright مهلة الإغلاق، يُترك ملفه الخاص دون حذف لتجنب العبث بملفات Chromium أثناء التشغيل.

التحقق المحلي المعزول: 11 اختبارًا ناجحًا (8 لاختبارات دورة الجلسات و3 لمسارات تخزين بيانات المستخدم). PR #202 أُدمج في `main` بتاريخ 2026-12-13 (مرجع الحالة: سجل الـPR على GitHub). لم يُنفذ بعد اختبار Windows فعلي أو تشغيل Playwright/Chromium حقيقي — خطوات القبول موثقة في [runbook قبول Windows](../plans/BROWSER_SESSION_LIFECYCLE_WINDOWS_ACCEPTANCE_AR.md)، والحالة الجارية متتبعة في [خطة إغلاق القدرات](../plans/LUNA_CAPABILITY_CLOSEOUT_PLAN_AR.md).

مسارات ملفات المتصفح تحفظ الآن تحت مجلد بيانات المستخدم (`LOCALAPPDATA` على Windows، و`XDG_DATA_HOME` على Linux عند ضبطه)، لا داخل مجلد تثبيت VEIO؛ أضيفت ثلاثة اختبارات لمسارات التخزين.

ملفات الجلسات لا تُحذف عند إغلاق VEIO؛ تظل منفصلة وقابلة لإعادة الفتح مع معرف المحادثة المحفوظ. الحذف النهائي لملف الجلسة يتم فقط عند حذف المحادثة وبعد توقف عامل المتصفح.

**تحديث 2026-12-13 — حالة الدمج:** دُمج PR #202 في `main`. السطران أعلاه عُدّلا ليعكسا الدمج بدل عبارة «لم يُدمج» القديمة. ما زال البند كله بلا قبول جهاز: تشغيل Playwright/Chromium حقيقي على Windows وفصل الجلسات وتبديل المزودات متبقية، وتنفيذها عبر runbook القبول المرجع أعلاه ضمن المرحلة 1 من خطة إغلاق القدرات.
