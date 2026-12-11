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
| Background Job Registry | **modules/core/veio_background_jobs.py** | تشغيل خلفي مستقل، وملكية مرتبطة بجلسة المحادثة، وحدود تزامن لكل مالك، وذاكرة مخرجات محدودة، وقراءة offset، وقراءة مراقب غير مستهلكة، وانتظار بمهلة، وإلغاء تعاوني، وتسوية first-wins |
| ربط Jobs بالوكيل | **main.py** | أدوات `job_output` و`job_list` و`job_kill` لكل جلسة. أداة `run_project_tests` تبدأ pytest في الخلفية بعد موافقة `shell`، وتقرأ المخرجات على دفعات 4KiB، وتحكم بالنتيجة من رمز خروج العملية؛ الإلغاء يطلب إيقاف العملية ويعلن killed بعد توقفها |
| تحسين محرك التذكيرات | **modules/learning/proactive_engine.py** | دعم اختياري لمناطق IANA صريحة للمواعيد المطلقة والمتكررة؛ daily/weekly/weekdays وCron والفواصل تحافظ على توقيت الجدار، وتتخطى الوقت غير الموجود عند DST وتختار fold=0 للوقت المكرر؛ الفواصل تحسب الزمن المنقضي عبر UTC |
| تفعيل السجلات والـJobs والتذكيرات | **main.py** و**modules/learning/proactive_engine.py** | chat_history.json يظل النسخة التوافقية الأساسية، وسجل SQLite يزامن بعد الحفظ الذري. Jobs تعمل داخل العملية ولا تستعاد بعد الإغلاق؛ التذكيرات تستمر في reminders.json وتستعيد المناطق الزمنية الصريحة، مع `tzdata` اختيارية على Windows |
| اختبارات جديدة | **tests/test_veio_tool_registry.py** و**tests/test_agent_task_lifecycle_persistence.py** و**tests/test_veio_session_event_store.py** و**tests/test_veio_background_jobs.py** | تغطي عقود الأدوات، والمهام والجلسات، والخصوصية، وملكية Jobs، والانتظار، والإلغاء، وحدود المخرجات |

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
| Background Jobs | أضيف `AgentJobRegistry` داخل `modules/core/veio_background_jobs.py` بملكية per-chat-session و`job_output/list/kill` وربط pytest بالخلفية؛ لكنه in-process فقط، والإلغاء تعاوني، ولا يرسل completion wake-up تلقائيًا ولا يستعيد العمليات بعد restart | توسيع Producers لمهام طويلة أخرى، وإضافة completion notice إلى الواجهة/دورة الوكيل، وبناء backend دائم فقط للمهام التي يمكن استئنافها بأمان؛ لا نحاول إعادة تشغيل عمليات قد تكون نفذت آثارًا جانبية |
| Schedule | `ProactiveEngine` الحالي يحفظ one-shot وinterval وdaily وweekdays وweekly وCron اختياريًا داخل `reminders.json`، مع pause/resume ومناطق IANA اختيارية ومعالجة DST؛ لكنه ليس Schedule service عامًا ولا يدعم RFC 5545 RRULE أو سياسة catch-up موحّدة أو target Session مستقلًا | إضافة RRULE محدود ومدروس، وسياسة catch-up موثقة، وتشغيل فوري اختياري، وتسليم الإشعار إلى Session مستهدفة، مع الحفاظ على `reminders.json` والتذكيرات القديمة؛ `croniter` و`tzdata` optional |
| Process Sandbox | تجهيز `.wsb` في VEIO لا يشغّل Sandbox ولا يفرض وحده عزل عمليات التطبيق | Backend حقيقي للعمليات على Windows أولًا، وإنفاذ قابل للقياس، وفشل مغلق عند تعذر العزل؛ لا تُسمى إضافة WASM أو تجهيز ملف .wsb عزلًا عامًا |
| Browser Provider lifecycle | VEIO لديه Playwright adapter بملف Chromium معزول وبوابة موافقة، كما أن لديه اختيارًا اختياريًا لمحرك browser-use | توحيد واجهة المزودين، وربط كل متصفح بالجلسة المالكة، وإغلاق الموارد المملوكة عند الإلغاء/انتهاء الجلسة، واختبارات التبديل بين المزودات |
| Profile and bundle composition | لدى VEIO متجر وإدارة Skills وMCP وWASM plugins موقعة وتثبيت مرحلي؛ لا نعيد بناء دورة الإضافة الأساسية | ما يزال مجالًا لتحسين Profiles/lockfiles وحل تبعيات الحزم وتوافق نسخ مجموعة إضافات وتراجع ذري لمجموعة كاملة |
| Agent Teams and Delegation Providers | VEIO لديه مجلس مراجعة ووكلاء متخصصين وSubagent manager محدود؛ لا يوجد حتى الآن نفس اتساع مزودي الأبناء الخارجيين ولوحة Team مشتركة | Provider registry للأبناء، fork من تاريخ الجلسة، رسائل وإيقاف واكتشاف الأبناء، ولوحة مهام مشتركة مع اعتماديات |
| Full Session Event Sourcing | أضيف سجل أحداث SQLite للجلسات والرسائل مع Replay وHash Chain، لكن `chat_history.json` ما زال نسخة التوافق الأساسية، والسجل لا يسجل بعد كل turn/tool/retry event أو عمليات fork | بعد إثبات الاستقرار: نقل ملكية الحالة تدريجيًا إلى event store، وإضافة أحداث turn/tool/cancellation/compaction وfork/resume مع ترحيل قابل للرجوع واختبارات على سجل محادثات حقيقي |
| Process Sandbox | تجهيز `.wsb` في VEIO لا يشغّل Sandbox ولا يفرض وحده عزل عمليات التطبيق | Backend حقيقي للعمليات على Windows أولًا، وإنفاذ قابل للقياس، وفشل مغلق عند تعذر العزل؛ لا تُسمى إضافة WASM أو تجهيز ملف .wsb عزلًا عامًا |
| Browser Provider lifecycle | VEIO لديه Playwright adapter بملف Chromium معزول وبوابة موافقة، كما أن لديه اختيارًا اختياريًا لمحرك browser-use | توحيد واجهة المزودين، وربط كل متصفح بالجلسة المالكة، وإغلاق الموارد المملوكة عند الإلغاء/انتهاء الجلسة، واختبارات التبديل بين المزودات |
| Profile and bundle composition | لدى VEIO متجر وإدارة Skills وMCP وWASM plugins موقعة وتثبيت مرحلي؛ لا نعيد بناء دورة الإضافة الأساسية | ما يزال مجالًا لتحسين Profiles/lockfiles وحل تبعيات الحزم وتوافق نسخ مجموعة إضافات وتراجع ذري لمجموعة كاملة |

لا يتم الادعاء بأن المجالات غير المكتملة قد تم استبدالها بمجرد إضافة أسماء أو واجهات لها. وبالأخص لا يتم إنشاء Sandbox شكلي أو السماح بتشغيل كود غير موثوق تحت اسم العزل.

## نتيجة التحقق

دُفعت دفعات Tool Registry وSession Event Store السابقة، ثم أضيفت Background Jobs واختباراتها. تشغيلات GitHub Actions القديمة **48809525719** و**48810363879** و**48811499286** لم تخصص Runner (`runner_id=0` و`steps=[]`). أحدث دفعة Jobs لها تشغيل جديد **48813307356**؛ يجب انتظار نتيجته الفعلية قبل إعلان الاختبارات ناجحة أو فاشلة.

## الخطوة الهندسية التالية

1. توسيع Job Producers إلى مهام طويلة أخرى، ثم إضافة إشعار اكتمال داخل واجهة VEIO دون polling.
2. إكمال Schedule بإضافة RRULE محدود وسياسة catch-up وتشغيل الآن وتسليم الإشعارات إلى Session محددة.
3. استكمال Event Sourcing لأحداث turn/tool/fork/resume ونقل ملكية الحالة تدريجيًا من JSON.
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
