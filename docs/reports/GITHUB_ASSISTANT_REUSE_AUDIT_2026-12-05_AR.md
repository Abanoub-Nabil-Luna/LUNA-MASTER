# مراجعة مشاريع المساعدين ونقل القدرات إلى LUNA-MASTER
**التاريخ:** 5 ديسمبر 2026  
**الفرع المستهدف:** `main`  
**المستودع:** `Abanoub-Nabil-Luna/LUNA-MASTER`

## الخلاصة التنفيذية

تم فحص مستودعات مساعدين صوتيين ووكلاء سطح مكتب ومشاريع مستوحاة من شخصيات خيالية، ثم مقارنة قدراتها بملفات LUNA-MASTER الحالية قبل اتخاذ قرار النقل.

النتيجة الأساسية: لا توجد فائدة من نسخ مشروع مساعد كامل إلى LUNA. معظم المشاريع إما مبنية على بنية مختلفة، أو تكرر أنظمة موجودة في LUNA، أو لا تحمل ترخيصًا يسمح بإعادة استخدام الكود، أو تنفذ بعض العمليات من دون ضوابط LUNA المركزية.

تم تنفيذ إضافة عملية بدل نسخ نظام متضارب: **وكيل متصفح أصلي لـLUNA** يستخدم Playwright اختياريًا، وبروفايل Chromium مستقل، وبوابة الصلاحيات المركزية، وفحص روابط الشبكة. أُضيفت اختبارات له وربطه بمركز التكاملات.

## مقارنة المصادر

| المصدر | ما يتفوق فيه أو يقدمه | المقارنة مع LUNA | القرار |
|---|---|---|---|
| [LobsterAI](https://github.com/netease-youdao/LobsterAI) — MIT | وكيل سطح مكتب متكامل، استخدام الكمبيوتر والمتصفح، تحرير Office، وكلاء متعددون، مهام مجدولة، MCP وقنوات مراسلة | أقوى كمنتج سطح مكتب جاهز وتجربة إنجاز العمل. بنيته Electron/React/TypeScript، ولذلك لا يمكن نقل واجهته ومحركه مباشرة إلى Python/PySide6 من دون إعادة كتابة كبيرة | مرجع معماري؛ لم يُنسخ التطبيق أو ملفاته كاملة |
| [OpenEidon](https://github.com/Yelt-sk/OpenEidon) — Apache-2.0 | مساعد محلي متعدد الواجهات، Playwright browser tools، مخزن مهام SQLite، تكاملات وذاكرة | أقرب إلى مكدس LUNA من ناحية Python، لكنه يعتمد على حزمة `openeidon` وأنواع وأدوات خاصة به. بعض أنظمته موجودة أصلًا في LUNA | استخدمت نمط أدوات المتصفح كمرجع للتنفيذ الأصلي؛ لم أنقل حزمة المشروع أو أدواته غير المتوافقة |
| [Browser-Use](https://github.com/browser-use/browser-use) — MIT | التحكم بالمتصفح عبر CDP، شجرة الوصول، إدارة الجلسات وقواعد النطاقات | أنماط شجرة الوصول تمت مواءمتها مع متصفح LUNA الأصلي؛ الـREPL وcloud agent الأصليان غير مناسبين لحدود الأمان الحالية | مكيّف جزئيًا في `loky_browser_agent.py`؛ لا تشغيل للـREPL |
| [JARVIS-MARK-I](https://github.com/artisticshashank/JARVIS-MARK-I) | أفكار قوية: avatar، مزامنة شفاه، Wake Word، ذاكرة، رؤية، تحكم بالكمبيوتر وUndo | بعض القدرات مفيدة كخارطة طريق، لكن المستودع لا يعرض ترخيصًا واضحًا، كما لم تثبت مراجعة مستقلة جودة كل ميزة | لم يُنسخ كود |
| [Priler/Jarvis](https://github.com/Priler/jarvis) | صوت محلي وRust/Tauri وSTT/Wake Word | مشروع WIP، README يذكر الروسية حاليًا، وترخيص CC BY-NC-SA 4.0 يفرض قيودًا غير تجارية ومشاركة بالمثل | لم يُنسخ كود إلى LUNA |
| [Sukeesh/Jarvis](https://github.com/sukeesh/Jarvis) — MIT | مجموعة أوامر ومهارات تقليدية: الطقس، النظام، الملفات، التحويلات والألعاب | مفيد كقائمة أفكار، لكن طبيعة CLI التقليدية تتداخل مع أدوات LUNA ولا تضيف عقلًا أو وكيلًا أقوى | لم يحدث نسخ تكراري للأوامر |
| [FRIDAY Offline](https://github.com/RayP11/Friday---Llama-Offline-AI-Assistant) | Ollama وLlama/Gemma وWhisper وSAPI5 على Windows | مرجع لفكرة الصوت المحلي، لكن المستودع لا يعرض ترخيصًا واضحًا ونشاطه البرمجي أقدم من المرشحين الرئيسيين | لم يُنسخ كود |
| [VEO-x](https://github.com/orion110/VEO-x) | مساعد طرفية Linux مع Ollama وfallback محلي | نموذج بسيط جدًا وليس وكيلًا مكتبيًا، ولا يظهر ترخيص واضح | لم يُنسخ كود |
| [HAL Voice Assistant](https://github.com/campwill/hal-voice-assistant) | Wake Word وVosk وOllama وPiper على Raspberry Pi | مرجع لصوت محلي وتجربة جهاز مدمج، وليس أساسًا لوكيل Windows مكتبي؛ لم يتضح ترخيص صالح للنقل من بيانات المستودع المفحوصة | مرجع فقط |
| [EDITH Glasses](https://github.com/zkhannnnn/Edith-Glasses) و[KITT AI](https://github.com/clonkbot/kitt-ai-2f7ed8) و[TARS Robot](https://github.com/sciencebanda09/TARS-Robot) | أفكار واجهات وأجهزة وتجارب مستوحاة من شخصيات خيالية | نماذج صغيرة أو أولية، وليست أنظمة مساعد مكتملة قابلة للدمج | أفكار مستقبلية فقط |

## ما وجدناه موجودًا بالفعل في LUNA

قبل النقل تمت مراجعة ملفات LUNA الفعلية، وليس الاعتماد على أسماء العناصر في الكتالوج فقط:

- `modules/core/luna_integrations.py` يحتوي بالفعل على MCP Client فوق SDK الرسمي، تفاوض تلقائي، pagination، تنقية الأسرار، HTTPS، وربط ببوابة الشبكة.
- `tests/test_integrations.py` يغطي MCP roundtrip والرفض قبل فتح النقل وتنقية الأسرار وقيود العناوين.
- `modules/core/loky_agent_loop.py` يحتوي حلقة وكيل بأدوات وصلاحيات وموافقات وحدود تكرار/زمن ومخرجات.
- `modules/foundation/permissions.py` و`modules/integration/gates.py` و`modules/core/luna_gate.py` توفر بوابة مركزية fail-closed. صلاحية `browser` موجودة أصلًا ضمن الصلاحيات عالية المخاطر التي تتطلب موافقة.
- `modules/core/loky_memory_plus.py` و`loky_daily_memory.py` توفران ذاكرة طويلة/يومية، تصحيح وتوحيد، وتصفية أسرار؛ مخزن OpenEidon للحقائق أبسط ولا يبرر استبداله.
- `modules/core/loky_skills.py` يدير المهارات المحلية وفق قيود LUNA؛ لا حاجة لنسخ إدارة مهارات أخرى بلا مراجعة توافق.
- كان لدى LUNA أدوات قراءة ويب وفحص عناوين؛ وأُضيف الآن وكيل Playwright أصلي للتنقل والفحص والتفاعل المحدود، مع موافقة مركزية. العزل بروفايل مستقل وليس Windows Sandbox.
- `modules/core/loky_skills.py` أصبح موصولًا بأدوات ToolAgent ككتالوج مهارات وتعليمات progressive-disclosure؛ السكريبتات لا تُنفّذ ولا تمنح صلاحيات.
- `modules/core/loky_windows_uia.py` موصول اختياريًا على Windows عند تثبيت pywinauto، وهو فحص قراءة فقط بموافقة `privacy_read`.
- `DocumentReader` أصبح يستخدم MarkItDown اختياريًا لامتدادات محلية محددة مع تعطيل plugins.
- QwenCleo-ASR وVoiceTuT-TTS أصبح لهما adapters داخل مسارات الصوت المعتادة، لكنهما اختياريان ويشترطان checkpoints محلية؛ الافتراضي لم يتغير عن Faster-Whisper/Edge TTS.

**ملاحظة عن مصفوفة الميزات:** مصفوفة 237 عنصرًا المنشورة ما زالت لقطة سابقة لهذه التعديلات. لا تُعتبر أي قدرة مكتملة قبل إعادة توليد أدلة المصفوفة واختبار Windows الفعلي حيث يلزم. سجل Browser Agent يحتاج إعادة تدقيق بعد التنفيذ الجديد.

## الملفات والتغييرات التي أضيفت

1. `modules/core/loky_browser_agent.py` — وكيل المتصفح الجديد:
   - يفتح جلسة Chromium بملف LUNA مستقل، ولا يرفق بملف Chrome الشخصي ولا ينسخ cookies.
   - يعرض عنوان الصفحة ونصها والعناصر التفاعلية بأرقام؛ ويتيح الضغط والكتابة في الحقول غير السرية.
   - يفحص URL قبل التنقل وطلبات HTTP(S) المحولة والموارد الفرعية عبر validator الموجود في LUNA.
   - يمنع Service Workers لأن اعتراض Playwright العادي لا يشمل الطلبات التي يعالجها Service Worker، ويربط مسار WebSocket المنفصل `route_web_socket` لفحص `ws/wss` قبل الاتصال.
   - يرفض العناوين المحلية/الخاصة، والـ schemes غير المدعومة، ورفع الملفات والتنزيلات، وحقول كلمات المرور والرموز والدفع.
   - لا ينفذ كود Python أو JavaScript يكتبه النموذج. نصوص الصفحات تُعرض كبيانات غير موثوقة.
   - كل عملية تفاعلية تمر عبر callback مرتبط بصلاحية `browser` المركزية.

2. `modules/core/luna_integrations.py` — ربط الأدوات الجديدة:
   - عرض حالة اعتماد المتصفح الاختياري في مركز التكاملات.
   - تسجيل الأدوات الأربع عند وجود Playwright.
   - تعيين `risk=costly`, `always_confirm=True`, `permission=browser`.
   - ربط لحظة التنفيذ بنفس الوصف الدقيق الذي يوافق عليه ToolAgent؛ لا تكفي موافقة النموذج وحدها.

3. `requirements-optional.txt` — إضافة Playwright كاعتماد اختياري فقط، حتى لا يتغير تثبيت LUNA الأساسي أو حزمة Windows قبل اختبار التوافق.

4. `tests/test_browser_agent.py` — اختبارات mocked لدورة حياة المتصفح، عزل البروفايل، منع العناوين الخاصة، منع الحقول السرية، والتحكم بالعناصر.

5. `tests/test_integrations.py` — اختبارات تسجيل الأدوات عند وجود Playwright، واختفاءها مع توضيح الإعداد عند عدم وجوده.

6. `third_party/browser-use/LUNA_IMPORT_NOTES.md` — تحديث قرار استخدام Browser-Use: المصدر المورّد يبقى مرجعًا فقط، والوكيل الحالي تنفيذ LUNA منفصل.

## تكاملات أضيفت بعد المراجعة الأولى

1. **Agent Skills:** ربط `SkillRegistry` مع `_build_agent_tools` في `main.py`. المهارات السبعة المضمنة تظهر في كتالوج الوكيل وتُحمّل عند الحاجة. القراءة فقط؛ لا تثبيت تلقائي ولا تنفيذ لسكريبتات المهارات.
2. **MarkItDown:** تفعيل fallback محلي في `DocumentReader` لامتدادات مسموحة فقط، مع `enable_plugins=False` وحدود حجم/نص، وإضافة اختبارات mocked وتجهيز PyInstaller عند تثبيت الاعتماد الاختياري.
3. **QwenCleo-ASR وVoiceTuT-TTS:** مسارات اختيارية لمدخل الصوت المصري ومخرجه. أزيلت معرفات Hugging Face الافتراضية من مسارات التحميل؛ لا تحميل أوزان تلقائي، ويلزم مجلد محلي محدد في `.env`. اختبار الأوزان الحقيقية والجودة الصوتية على جهاز المستخدم ما زال مطلوبًا.
4. **وضع الخصوصية:** `ModelRouter` أصبح يدعم `allow_cloud=False`، ومررت كل نداءات نموذج LUNA من wrappers مركزية تقرأ حالة الخصوصية. في الوضع الخاص تُستبعد جميع المزودات السحابية ويفشل الطلب مغلقًا إذا لم يوجد Ollama محلي. الصور لا تُرسل إلى Gemini في الوضع الخاص.
5. **Windows UIA:** تكامل pywinauto لم يعد مرشحًا مؤجلًا؛ `IntegrationHub.tool_specs()` يسجل `LUNAWindowsUIInspector` على Windows عند توفر الحزمة. الأدوات للقراءة فقط، وتحتاج موافقة `privacy_read`، ولا تنفذ نقرًا أو كتابة.

التفاصيل التشغيلية والاعتماديات والحدود مسجلة في `docs/reports/ACTIVE_RUNTIME_INTEGRATION_STATUS_AR.md`.
## حدود أمان المتصفح بعد مراجعة مسارات الشبكة

- العزل الحالي هو **بروفايل Chromium مستقل**؛ ليس Windows Sandbox أو AppContainer أو حاوية OS. عملية Chrome تعمل بهوية المستخدم نفسها وبصلاحياته، لذلك لا نصفه بأنه sandbox كامل.
- تضاف `service_workers="block"` لأن توثيق Playwright يوضح أن `BrowserContext.route()` لا يعترض الطلبات التي يتعامل معها Service Worker. كما يضاف `BrowserContext.route_web_socket()` (متاح منذ Playwright 1.48) لفحص عناوين WebSocket قبل اتصال الصفحة بها.
- فحص DNS يجري قبل الاتصال، لكنه لا يثبت العنوان المحلول على الاتصال اللاحق؛ ما زال DNS rebinding/TOCTOU احتمالًا. لا يغطي هذا المسار جميع بروتوكولات الشبكة مثل WebRTC/UDP، ولا يمنع ثغرات متصفح أو هروبًا من عملية المتصفح.
- لذلك لا تستخدم وكيل المتصفح مع صفحات غير موثوقة على جهاز يحوي أسرارًا حساسة على أساس أنه معزول عن نظام التشغيل. العزل الأقوى يحتاج Windows Sandbox/AppContainer أو VM وسياسة Firewall مستقلة، ويجب اختباره قبل اعتماده.
- الاختبارات الحالية mocked، بما فيها رفض WebSocket الخاص والسماح بـWSS عام وحجب Service Workers؛ لم يثبت بعد اختبار اتصال متصفح فعلي على Windows.

مرجع Playwright: [BrowserContext.route](https://playwright.dev/python/docs/api/class-browsercontext#browser-context-route) و[BrowserContext.route_web_socket](https://playwright.dev/python/docs/api/class-browsercontext#browser-context-route-web-socket).

## Windows UI Automation (pywinauto) — تكامل اختياري محدود

أُضيف adapter أصلي في `modules/core/loky_windows_uia.py` واستدعاؤه من `IntegrationHub.tool_specs()` عند توفر pywinauto على Windows. يعرض النوافذ وعناصر UIA وبياناتها الوصفية فقط؛ لا يضغط ولا يكتب ولا يقرأ قيم النص/التحرير. كل فحص يحتاج موافقة `privacy_read` منفصلة. الحزمة اختيارية في `requirements-optional.txt`، ولا يزال اختبار Windows فعلي مطلوبًا. لا يعني ذلك أن Windows-MCP daemon فُعّل أو أن قرار D-06 تغير.

## متابعة المقارنة: Scheduler في OpenEidon

أظهر فحص `src/openeidon/scheduler/` في OpenEidon (Apache-2.0) وجود ميزات lifecycle مفيدة: pause/resume/cancel، أنواع once/interval/cron، وسجل تشغيل محفوظ. لم ننقل مشغّل OpenEidon نفسه لأنه ينفّذ prompts وأدوات AI تلقائيًا من thread خلفي، خارج موافقة LUNA اللحظية.

بدلًا من ذلك، طُبّقت الأجزاء الآمنة على محرك تذكيرات LUNA الموجود `modules/learning/proactive_engine.py`:

- تذكيرات قابلة للإيقاف والاستئناف مع حفظ الحالة في `reminders.json`.
- سجل آخر 20 وقت إطلاق لكل تذكير، مع استمرار التوافق مع سجلات التذكيرات القديمة.
- دعم خمسة حقول Cron. التعبيرات البسيطة من نمط `minute hour * * *` تعمل دون اعتماد إضافي؛ التعبيرات المتقدمة تحتاج `croniter` الاختياري.
- إذا غاب `croniter` بعد وجود تعبير متقدم محفوظ، لا يُحذف التذكير؛ يُعلّق عند موعده مع حالة `croniter_required` ويمكن استئنافه بعد تثبيت الاعتماد.
- أضيفت أداتا `pause_luna_reminder` و`resume_luna_reminder` إلى `CapabilityRuntime`، وكلتاهما تتطلبان موافقة كتابة محلية صريحة.

لم نُضف جدولة لتنفيذ prompts أو أوامر نظام أو أدوات أخرى تلقائيًا في الخلفية؛ هذا يحتاج نظام موافقات مجدولًا يعيد طلب الموافقة لكل فعل وقت التنفيذ.

## ما لم يُنقل ولماذا

- لم تُنسخ ملفات MCP من OpenEidon لأن LUNA تملك بالفعل تكاملًا رسميًا وأوسع اختبارًا؛ إضافة عميل ثانٍ كانت ستكرر البروتوكول وقد تتجاوز بوابة الموافقات.
- لم تُنسخ أدوات Browser-Use أو OpenEidon كما هي؛ بعضها يسمح بالتجاوز عند غياب فحص SSRF أو لا يربط كل فعل ببوابة LUNA. استُخدمت الفكرة العامة ونُفذ adapter محدود وآمن نسبيًا داخل LUNA.
- لم تُنسخ حلقة OpenEidon المجدولة لتشغيل prompts تلقائيًا؛ التنفيذ المجدول لأدوات الوكيل يحتاج سياسة موافقة ومراجعة منفصلة قبل تشغيله من الخلفية.
- لم تُنسخ JARVIS-MARK-I أو FRIDAY أو VEO-x أو EDITH/KITT/TARS code بسبب غياب ترخيص واضح في المستودعات المفحوصة، أو كونها تجارب صغيرة، أو لأنها لا تتوافق مع بنية LUNA.
- لم يُستبدل نظام الذاكرة أو الوكلاء أو التكاملات في LUNA بمشاريع أخرى لمجرد أنها تحمل الاسم نفسه.

## طريقة تفعيل وكيل المتصفح

1. ثبّت الاعتماد الاختياري: `pip install -r requirements-optional.txt`.
2. لو Google Chrome مثبت على الجهاز، سيستخدمه LUNA داخل بروفايل منفصل. لو غير مثبت، نزّل Chromium بالأمر: `python -m playwright install chromium`.
3. أعد تشغيل LUNA.
4. في وضع المحادثة العادي، يطلب الوكيل موافقتك قبل فتح الصفحة، فحصها، الضغط أو الكتابة. كل عملية تفاعلية تتطلب موافقة مستقلة.

## حدود التحقق

- اختبارات المتصفح الجديدة تستخدم mocks؛ وهي تختبر بوابة الصلاحيات والمنطق دون فتح Chrome فعلي.
- يلزم اختبار على Windows حقيقي للتأكد من تثبيت Chromium، وعمل المسارات، وسلوك التحويلات، وأن الرفض لا ينتج عنه أي أثر جانبي.
- لا يُعد وكيل المتصفح مكتمل التحقق على الجهاز حتى اجتياز ذلك الاختبار.
- لا توجد ملفات من المستودعات الخارجية نُسخت حرفيًا إلى runtime؛ ما تم اعتماده هو تنفيذ LUNA أصلي يستفيد من المقارنة والأنماط التي تمت مراجعتها.


## متابعة التنفيذ — 5 ديسمبر 2026
- أضيفت أوامر عربية مباشرة داخل `main.py` لإنشاء تذكيرات Cron، عرض حالة التذكير، إيقافه مؤقتًا، استئنافه، وإلغائه؛ كما تم تحديث رسالة المساعدة.

- أضيف دعم Cron والإيقاف/الاستئناف وسجل آخر 20 إطلاقًا داخل محرك التذكيرات المحلي.
- أضيفت أداتا الإيقاف والاستئناف ببوابة fs_write وموافقة مطلوبة.
- أضيف croniter كاعتماد اختياري، مع fallback محدود للتعبيرات اليومية البسيطة.
- أصلحت اختبارات capability runtime بإضافة FakeReminderManager وFakeOrchestrator واستيراد pytest صراحةً؛ لم تعد الاختبارات تعتمد على أسماء غير معرّفة.
- أضيفت اختبارات لـCron وpause/resume والاستمرار بعد إعادة التشغيل.
- لا تزال نتيجة GitHub Actions غير ناجحة في آخر عمليات الفحص، وسجلات job لم تكن متاحة عبر موصل GitHub؛ لذلك لا ندّعي اجتياز CI أو اختبار جهاز Windows.


## متابعة إضافية — صوت محلي وتنقية سجلات الأخطاء

### تكاملات الصوت الاختيارية
- تم نقل إصلاح مزود ASR المحلي QwenCleo إلى modules/core/loky_speech.py: يتطلب LOKY_ASR_PROVIDER=qwencleo وLOKY_QWENCLEO_MODEL_PATH إلى مجلد checkpoint موجود. لا يقبل Hugging Face model ID ولا ينزّل أوزانًا تلقائيًا ولا يرجع خفيةً إلى Whisper عند فشله.
- تم إضافة محوّل VoiceTuT إلى modules/core/loky_speech.py: يتطلب LOKY_TTS_BACKEND=voicetut وLOKY_VOICETUT_MODEL_PATH الذي يحتوي reference_speakers/references.json. الافتراضي يبقى Edge TTS.
- أضيفت اختبارات regression لاختيار QwenCleo صراحةً وعدم fallback غير المقصود، ولتوليد WAV باستخدام VoiceTuT. لم يتم تشغيل النموذج بأوزان حقيقية؛ القياس الصوتي على جهاز Windows ما زال مطلوبًا.
- تم تحديث توثيق third_party/README.md وUPSTREAM.md للمزودين ليطابق أسماء متغيرات البيئة الفعلية.

### تنقية سجلات الأخطاء
- تمت مراجعة LobsterAI src/main/libs/sanitizeForLog.ts ومقارنته مع modules/core/loky_safety_net.py.
- أضيفت sanitize_log_text() في LUNA لحجب مفاتيح API والرموز وبيانات Authorization/Cookie وكلمات المرور وبيانات الدخول في URL والمفاتيح الخاصة الشائعة، مع حد صارم لطول كل إدخال.
- أصبح write_error() ينقّي traceback واسم مصدر الخطأ قبل حفظهما في loky_errors.log، كما ينقّي read_error_log() السطور القديمة وقت العرض حتى لا تكشف سجلات ما قبل التحديث أسرارًا في الواجهة.
- أضيفت اختبارات تغطي الحجب وحد طول السجل وعرض السجل التاريخي بأمان. لا تُعدّل القراءة محتوى ملفات السجلات التاريخية على القرص؛ التنقية تتم عند العرض.
- أُعيد استخدام المنقّي في تسجيل JSONL الخاص بوكيل الكمبيوتر: تُحذف نصوص الإدخال المكتوبة بالكامل من سجل الإجراء (ويُسجل طولها فقط)، وتُحجب قيم المفاتيح الحساسة داخل الحقول المتداخلة قبل كتابة JSON، مع الحفاظ على صلاحية JSON بعد التنقية. أضيف اختبار يقرأ سجل الوكيل بعد التنقية عبر json.loads ويتأكد من عدم وجود الأسرار التجريبية.

### جرد المصادر والتحقق من البصمات
- OpenEidon: 1,676 ملفًا upstream عند commit المثبّت؛ تم الاحتفاظ بـ1,650 ملفًا مطابقًا ببصمة Git، بينها كامل src/openeidon/ (777 ملفًا) وtests/ (519 ملفًا). الستة والعشرون المتبقية هي 25 صورة/أيقونة وملف uv.lock؛ لا يوجد اختلاف بصمة بين أي ملف منقول والمصدر المثبّت.
- LobsterAI: تم الاحتفاظ بـ309 ملفات مختارة من شجرة upstream المثبّتة ذات 4,322 ملفًا. UPSTREAM_BLOB_MANIFEST.tsv يحتوي 309 إدخالًا، والتحقق أعاد صفر ملفات مفقودة وصفر اختلافات Git blob SHA. هذا subset مقصود وليس نسخة كاملة.

### التحقق الحالي وقيوده
- GitHub Actions ما زال ينشئ job بحالة failure قبل بدء أي خطوة: runner_id=0 وrunner_name فارغ وsteps=[] وlogs_url=null. هذا فشل تخصيص Runner وليس نتيجة pytest فعلية.
- لم تُشغّل اختبارات Windows أو PySide/Playwright/نماذج الصوت فعليًا على جهاز المستخدم في هذه المراجعة. تبقى هذه الاختبارات شرطًا قبل اعتماد التشغيل الكامل.

## تكييف إضافي من Hermes — تنقية مخرجات الوكلاء المتخصصين

- نُقلت فكرة redaction قبل handoff من `agent/subagents/redaction.py` في Hermes، لكن بدل بناء مدير subagents مستقل، استُخدم منقّي LUNA الموجود `sanitize_log_text()`.
- `Orchestrator.run_agent()` في `modules/core/loky_agents.py` ينقّي مخرج كل وكيل متخصص قبل أن يصل إلى المجلس أو إلى المستهلك الأعلى، بما يشمل الأنماط الشائعة لمفاتيح API وBearer tokens وJSON credential fields، مع حد أقصى لطول النص.
- أضيف اختبار `test_specialist_agent_outputs_are_redacted_before_parent_handoff` في `tests/test_loky_agents_specialists.py`.
- لم يُنقل `SubAgentManager` أو OS-process workers أو supervisor من Holix؛ LUNA لديها `Orchestrator` المتزامن ومخطط مهامها الحالي، وإضافة مدير عمليات منفصل ستكرر حالة المهمة والموارد قبل وجود تكامل إنتاجي يبررها.

## مراجعة إضافية — إغلاق فجوة موافقة MCP المركزية (6 ديسمبر 2026)

أظهر التدقيق أن حقول permission=network وalways_confirm=True في ToolSpec لا تكفي وحدها إذا لم يستهلك عميل النقل الموافقة المركزية عند تنفيذ العملية. لذلك أضيف الربط الفعلي داخل MCPClient وIntegrationHub:

- قبل list_tools() يطلب عميل MCP استهلاك موافقة واحدة موصوفة حرفيًا: MCP server {server}: tools/list.
- قبل call_tool(name, ...) يطلب موافقة منفصلة مربوطة باسم الأداة: MCP server {server}: tools/call:{name}.
- يمر التحقق عبر luna_gate.require("network", description, origin="agent")، ويستهلك ExecutionGate الموافقة المربوطة ذات الاستخدام الواحد من ApprovalManager.
- تهيئة Streamable HTTP والإشعار notifications/initialized جزء من الطلب الأعلى الذي تمت الموافقة عليه؛ لا تُستهلك موافقات إضافية لرسائل البروتوكول الداخلية.
- إذا لم يُمرر رابط التفويض إلى MCPClient، يفشل الاتصال قبل أي HTTP I/O. تكاملات التطبيق التي ينشئها IntegrationHub تمرر رابط البوابة دائمًا.
- أضيفت اختبارات تستخدم ExecutionGate وPermissionManager الحقيقيين لإثبات استهلاك موافقتين منفصلتين، ورفض العملية عند غياب الموافقة، واختبار fail-closed عند غياب callback.
- اختبارات النقل المحلي تستخدم callback اختبارًا صريحًا؛ لا يعني ذلك أن خادم Windows-MCP الخارجي مُثبت أو شغّال.

أُبقي Windows-MCP معطلًا افتراضيًا. هذا التعديل لا يثبت daemon ولا يضيف أدوات نقر/كتابة مباشرة إلى النظام؛ الخادم المحلي يظل برنامجًا منفصلًا على الجهاز الحقيقي وخارج OS sandbox.

**التحقق:** أُضيفت الاختبارات إلى tests/test_integrations.py وtests/test_windows_mcp_gate.py. آخر تشغيل GitHub Actions المتاح قبل هذا التوثيق فشل قبل تنفيذ أي خطوة بسبب runner_id=0 وsteps=[]، لذلك لا نسجل نتيجة pytest أو Windows build ناجحة حتى يحصل job على Runner وينفذ الاختبارات فعليًا.

## تكييف A2A 1.0 — تواصل اختياري مع وكلاء خارجيين (6 ديسمبر 2026)

تمت مراجعة عميل OpenEidon القديم في third_party/openeidon/src/openeidon/a2a/؛ يستخدم عقد A2A 0.1 القديم (مسار agent.json وtasks/send)، ولذلك لم يتم وصله بالتشغيل. بدلًا منه أضيف عميل LUNA أصلي محدود يطابق A2A v1.0.1:

- اكتشاف Agent Card من /.well-known/agent-card.json.
- اختيار أول واجهة JSONRPC المعلنة بالإصدار 1.0، مع التحقق من HTTPS العام وتقييد endpoint إلى نفس origin الخاص ببطاقة الوكيل.
- إرسال SendMessage عبر JSON-RPC 2.0 مع A2A-Version: 1.0 ودور ROLE_USER، وإرسال جزء text/plain واحد فقط.
- متابعة المهمة عبر GetTask، مع إرجاع النصوص الموجودة في status message وartifacts.
- ثلاثة أدوات اختيارية: a2a_discover وa2a_send_message وa2a_get_task، لا تظهر إلا لو أُضيف الوكيل صراحة في integrations.json ضمن agents.
- بيانات Agent Card والرسائل ونتائج المهام الخارجة من الوكيل تُعرض بعلامة صريحة أنها بيانات بعيدة غير موثوقة وليست تعليمات للنظام؛ أضيف اختبار تحقق من التحذير في أداة الاكتشاف ومخرجات الرسالة/المهمة.
- كل عملية تستهلك موافقة network منفصلة ومربوطة باسم الوكيل والعملية؛ موافقة الإرسال مربوطة ببصمة SHA-256 للنص ولا تُسجل الرسالة في وصف الموافقة.
- رفض التحويلات، الروابط التي تحتوي بيانات دخول أو query/fragment، المضيف المختلف عن مصدر البطاقة، والبطاقات الموقعة التي لا يوجد verifier محلي للتحقق منها.
- فحص DNS والعناوين العامة مؤجل إلى ما بعد استهلاك موافقة العملية، مباشرة قبل كل HTTP request؛ تحميل الإعداد وتهيئة العميل لا يجريان DNS أو اتصالًا. هذا يخفف SSRF قبل الاتصال لكنه لا يثبت عنوان IP عبر اتصال HTTP ولا يلغي DNS rebinding بالكامل.
- المصادقة المعلنة مطابقة مع Agent Card: HTTP Bearer/Basic على Authorization وAPI-key في header فقط. OAuth/OIDC/mTLS وAPI-key في query/cookie تظل مرفوضة؛ `key_prefix` فارغ افتراضيًا، ويُضبط `Bearer ` صراحةً عندما يكون المخطط Bearer.
- لا streaming ولا OAuth/OIDC/mTLS ولا رفع/تنزيل ملفات أو بيانات URL؛ هذا تنفيذ نصي محدود وليس SDK كاملًا لكل ميزات A2A.

أضيفت tests/test_a2a_client.py لاختبار الاكتشاف والإرسال والمتابعة وبروتوكول JSON-RPC وترويسة الإصدار، ورفض البطاقات الموقعة والتحويلات وتغيير origin، واستهلاك الموافقات الحقيقية عبر ExecutionGate وPermissionManager. وأضيف اختبار في tests/test_tool_agent_permission_gate.py ليثبت أن ToolAgent ينشئ نفس أوصاف الموافقة.

المواصفة المرجعية: https://a2a-protocol.org/v1.0.1/specification/ . الحقول المستخدمة تشمل supportedInterfaces وprotocolBinding=JSONRPC وprotocolVersion=1.0، وSendMessage، وMessage.role=ROLE_USER، وترويسة A2A-Version. بطاقة الوكيل الموقعة تُرفض حاليًا حتى يضاف تحقق JWS/JCS.

إعداد يدوي اختياري موثق في third_party/README.md؛ لا يوجد اكتشاف تلقائي لوكلاء الإنترنت ولا اتصال عند بدء LUNA.
- تم تحديث مرجع المواصفة إلى A2A v1.0.1 (آخر إصدار منشور وقت المراجعة). ترويسة `A2A-Version` وقيمة `protocolVersion` تظلان `1.0`؛ فروق patch لا تغيّر مستوى التوافق. يلتزم JSON-RPC binding بـ`application/json`.
