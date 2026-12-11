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

هذه منظومة مختلفة عن Plugin Manager في Harness، وفي جانب عزل كود Python والتحقق من التوقيع يملك VEIO أساسًا مهمًا يجب البناء عليه لا حذفه. ومع ذلك، Eryx/WASM ليس Sandbox عامًا لعمليات Windows ولا يثبت وحده عزل الكمبيوتر بالكامل.

## ما تم دمجه في الكود

| مجال Harness | تطبيق VEIO | أثر التغيير |
|---|---|---|
| Tool Registry والعقود | **modules/core/veio_tool_registry.py** | سجل أدوات هرمي، ونطاقات، وShadowing، وتسجيل قابل للإزالة، وقيود allow/deny، والتحقق من مخططات JSON للمدخلات والمخرجات، وحدود حجم وبيانات JSON، وتسلسل الأدوات غير الآمنة للتوازي |
| تكامل Agent Loop | **modules/core/loky_agent_loop.py** | تكييف أدوات VEIO القديمة عبر Legacy Adapter، ورفض مفاتيح المعاملات غير المعلنة، والتحقق من JSON قبل التنفيذ؛ كل التنفيذ يمر عبر registry مع قفل وأحداث lifecycle، مع الحفاظ على هوية نفس كائن المعاملات حتى تظل موافقة VEIO مرتبطة بالفعل نفسه وتُرفض إذا عدّل handler الهدف بعد الموافقة |
| سجل دورة حياة Agent | **modules/core/agent_task_lifecycle.py** | سجل SQLite اختياري قائم على أحداث متتابعة مع Hash Chain، واستعادة الحالات بعد انقطاع التطبيق، وتسجيل حالة الموافقات والتقدم والتحقق |
| تفعيل السجل | **main.py** | يستخدم VEIO سجلًا محليًا تحت lok_data/agent_task_lifecycle.sqlite3 ويغلق الاتصال عند خروج العملية |
| اختبارات جديدة | **tests/test_veio_tool_registry.py** و**tests/test_agent_task_lifecycle_persistence.py** | تغطي التحقق، والنطاقات، والقيود، والاستعادة، والخصوصية، وكشف تلف سلسلة الأحداث |

### حدود السجل الدائم

السجل يحفظ بيانات تشغيلية فقط: رقم المهمة، النمط، المرحلة، عدادات التقدم والموافقات، وملخص التحقق ونوع الخطأ. لا يحفظ نص المستخدم، أو معاملات الأدوات، أو الصور، أو النص المقروء من الشاشة.

حماية append-only وHash Chain وسيلة كشف أخطاء وتعديلات اعتيادية، وليست توقيعًا بمفتاح مستقل أو تشفيرًا للقرص. شخص يملك صلاحية تعديل قاعدة البيانات يستطيع نظريًا إعادة كتابة القاعدة وسلسلتها؛ لذلك لا نسميها سجلًا مقاومًا للمهاجمين أو نظام تدقيق أمنيًا معتمدًا.

## ما لم يتم استبداله بعد

| المجال الأقوى في Harness | حالة VEIO الحالية | ما يلزم قبل إعلان الاستبدال |
|---|---|---|
| Session Event Store كامل | تم تقوية سجل مهام الوكيل فقط؛ سجل المحادثات لم يتحول بالكامل إلى Event Store | ترحيل تدريجي مع Replay، وFork/Resume، واختبارات توافق البيانات القديمة |
| Plugin Transactions | VEIO لديه بالفعل Runtime اختياري داخل Eryx/WASM لا يستورد كود الإضافة في Python host، ومعاينة وفحصًا وتثبيتًا ذريًا عبر staging، وتعطيلًا افتراضيًا للإضافات الجديدة، وموافقة مرتبطة ببصمة الكود والمدخلات، وإزالة وتوقيعًا عبر Sigstore؛ كما أن مركز الإضافات يدير Skills وMCP وPython plugins | لا نعيد بناء هذا النظام ولا نستبدله. التحسين المحتمل هو Resolver لتبعيات الحزم وإدارة Profiles/Locks وتوافق الإصدارات وتجربة rollback أوسع على مستوى مجموعة إضافات كاملة |
| Native Windows CUA | VEIO لديه ComputerAgent وPyAutoGUI وWindows UIA للفحص؛ لا يوجد بعد مزود Native مكافئ متكامل مع صلاحيات التطبيقات والنوافذ | Helper موثوق مبني بـWindows UI Automation، وصلاحيات per-app/per-window، ولقطات وأوامر مسجلة، واختبارات على Windows فعلي |
| Process Sandbox | تجهيز .wsb في VEIO لا يشغّل Sandbox ولا يفرض وحده عزل عمليات التطبيق | Backend حقيقي لكل نظام، وقياس مستوى الإنفاذ، واختبار رفض الكتابة خارج Workspace، ومعالجة فشل العزل دون فتح التنفيذ |
| Browser Providers | VEIO لديه Playwright adapter مع ملف Chromium معزول وبوابة موافقة | Provider seam، وإدارة موارد Session، وإغلاق الموارد عند الإلغاء، واختبار مزودات متعددة |
| UI Plugin Lifecycle | لدى VEIO متجر ومثبت ومصادر اكتشاف؛ لا يملك بعد كل خصائص إدارة الحزم والمعالجة الذرية في Harness | صفحات حالات واضحة، وإلغاء تثبيت مؤكد، وإعادة محاولة، ومزامنة واجهات الإضافات، وتقرير تبعيات وأخطاء |

لا يتم الادعاء بأن المجالات غير المكتملة قد تم استبدالها بمجرد إضافة أسماء أو واجهات لها. وبالأخص لا يتم إنشاء Sandbox شكلي أو السماح بتشغيل كود غير موثوق تحت اسم العزل.

## نتيجة التحقق

دُفعت التعديلات إلى main، وظهرت تشغيلات GitHub Actions **48809525719** و**48810363879**. انتهى الاثنان بـfailure قبل تخصيص أي Runner: بيانات الوظائف أظهرت runner_id=0 وsteps=[]، مع تخطي بناء Windows. لذلك لم تنفذ خطوات الاختبار؛ لا يمكن اعتبارها نجاحًا ولا فشلًا برمجيًا، وما زال CI الفعلي الكامل مطلوبًا.

## الخطوة الهندسية التالية

1. إغلاق اختبارات Tool Registry ودورة حياة المهام على Runner فعلي.
2. تحويل مركز الإضافات إلى معاملات تثبيت وتفعيل وتراجع آمنة، مع الحفاظ على عدم تشغيل أي Plugin تلقائيًا.
3. تنفيذ Windows CUA Native على مزود مستقل، ثم اختباره على Windows.
4. بناء Sandbox حقيقي مع إنفاذ قابل للقياس؛ لا يُربط بتنفيذ مهام VEIO قبل إثبات الحدود.
5. دراسة ترحيل سجل المحادثات إلى Event Store دون كسر ملفات المستخدم القديمة.

## مراجع المصدر

- Harness README: https://github.com/deepseek-ai/deepseek-harness
- Harness packages: https://github.com/deepseek-ai/deepseek-harness/tree/master/packages
- Tool execution contracts: https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/tools.md
- Agent loop: https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/core/agent-loop/README.md
- Approval lifecycle: https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/approval.md
- Sandbox semantics and limitations: https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/sandbox.md
- Computer Use: https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/computer-use.md
- Safety notice: https://github.com/deepseek-ai/deepseek-harness/blob/master/SAFETY.md
