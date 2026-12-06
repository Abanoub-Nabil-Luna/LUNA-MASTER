# حالة تحويل المكونات إلى تشغيل فعلي داخل LUNA MASTER

**تاريخ المراجعة:** 5 ديسمبر 2026  
**الفرع:** `main`  
**النطاق:** مراجعة شجرة المستودع وملفات التشغيل والربط والاختبارات، وليس تعداد أسماء المشاريع وحده.

## النتيجة العامة

تمت مراجعة 3,430 ملفًا في المستودع عند رأس main بتاريخ 5 ديسمبر 2026. يوجد 633 ملفًا مرجعيًا تحت `docs/research/imported/` موزعة على 20 مشروعًا، و2,241 ملفًا تحت `third_party/`.

**وجود ملف مستورد لا يعني أنه يعمل داخل LUNA.** ملفات `docs/research/imported/` تظل أدلة ومقاطع مقارنة، أما ما تم تبنيه في التشغيل فيوجد في وحدات LUNA الأصلية تحت `modules/` أو في أدوات التطبيق `main.py`.

التغييرات الجديدة الموثقة في هذه المراجعة نقلت عدة قدرات من مرحلة المرجع إلى التنفيذ الفعلي أو التكامل الاختياري. ولم يتم تشغيل REPLs أو أنظمة مستقلة بصلاحياتها الخاصة داخل التطبيق.

## 1. المكونات التي أصبحت مربوطة بالتشغيل

| المصدر/الفكرة | تنفيذ LUNA المستخدم فعليًا | حالة التفعيل | حدود التشغيل |
|---|---|---|---|
| Hermes child-output redaction pattern | `Orchestrator.run_agent()` ومرحلة مراجعة/توليف `Orchestrator.council()` في `loky_agents.py` تمرّر إجابات الوكلاء والتناقضات والنتيجة النهائية عبر `sanitize_log_text()` | مفعّل لجميع الوكلاء المتخصصين ومخرجات المجلس | يحجب أنماط الأسرار الشائعة ويضع حدًا أقصى لطول المخرج؛ لا ينقل نظام Hermes كاملًا ولا يضمن كشف كل سر غير نمطي |
| Agent Skills / OpenVoiceOS patterns | `modules/core/loky_skills.py` موصول داخل `_build_agent_tools` في `main.py` | مفعّل؛ يعرض المهارات ويحمّل تعليماتها عند الحاجة | 7 مهارات مدمجة؛ القراءة فقط. سكريبتات المهارات لا تُنفذ، و`.agents/skills` الخاص بالمشروع غير موثوق افتراضيًا |
| Leon tool/memory patterns | `ToolAgent`, `loky_agent_loop.py`, `loky_dialog_memory.py`, `loky_memory_plus.py` | الوظائف المقابلة موجودة ومتصلة بمسار LUNA | لا يتم تشغيل وكيل Leon الأصلي أو استبدال مخازن LUNA |
| CrewAI multi-agent/task patterns | `loky_agents.py`, `ToolAgent`, `loky_hub.py`, `loky_foundation.py` | التوجيه ومجلس المراجعة ومخطط المهام متصلون | مهام التنفيذ الحساسة ما زالت تحتاج موافقة؛ لا يتم تشغيل CrewAI runtime المكرر |
| Browser Use accessibility patterns | `modules/core/loky_browser_agent.py` | مفعّل عند تثبيت Playwright؛ الأدوات الأربع مسجلة في `IntegrationHub` | ملف متصفح LUNA منفصل؛ لا REPL ولا CDP خام ولا ادعاء بعزل OS كامل |
| Browser Use accessibility snapshot | DOM/ARIA snapshot في `loky_browser_agent.py` | مفعّل مع أداة فحص الصفحة | يقرأ أسماء الوصول والعناوين ومناطق الصفحة وحالات العناصر؛ لا يقرأ قيم حقول الإدخال أو معاملات/fragment الروابط |
| pywinauto UIA | `modules/core/loky_windows_uia.py` | تكامل اختياري موصول تلقائيًا على Windows عند وجود pywinauto | قراءة فقط للنوافذ وعناصر UIA؛ لا نقر أو كتابة أو قراءة قيم Edit/Text؛ موافقة `privacy_read` لكل استدعاء |
| MarkItDown | `DocumentReader._read_with_markitdown` في `lok_capabilities.py` | تكامل اختياري فعلي عند تثبيت الحزمة | ملفات محلية محددة فقط، `enable_plugins=False`، حدود حجم ونص؛ لا URLs أو ZIP أو خدمات صور/صوت سحابية |
| QwenCleo-ASR | `loky_speech.py` + `loky_qwencleo.py` | تكامل ASR اختياري مربوط بمسار الميكروفون | لا يعمل افتراضيًا؛ يتطلب تثبيت `requirements-qwencleo.txt` ومجلد أوزان محلي في `LOKY_QWENCLEO_MODEL_PATH` |
| RealtimeSTT | `loky_speech.py::create_realtimestt_recorder` ويستخدمه `VoiceWorker` و`ContinuousVoiceWorker` | تكامل ASR اختياري مربوط للإدخال اللحظي والاستماع المستمر | اختياره عبر `LOKY_ASR_BACKEND=realtimestt` وتثبيت `requirements-realtimestt.txt`؛ يلزم اختبار ميكروفون/Windows، وقد يحتاج نموذج Faster-Whisper إلى تنزيل أول مرة ما لم يكن مخزنًا محليًا |
| VoiceTuT-TTS | `loky_speech.py::synthesize_voicetut` يستدعيه `TTSWorker` | تكامل TTS اختياري مربوط بمسار إخراج الصوت | لا يعمل افتراضيًا؛ يتطلب `requirements-voicetut.txt` ومجلد checkpoint محليًا مع `reference_speakers/references.json` |
| openWakeWord | `modules/core/lok_wake_word.py::WakeWordWorker` | backend اختياري موصول لكلمة التنشيط | يلزم اختيار `LOKY_WAKEWORD_BACKEND=openwakeword` وتوفير نموذج محلي مخصص ومرخّص في `LOKY_OPENWAKEWORD_MODEL_PATH`؛ لا يوجد نموذج «لونا» عربي مضمّن |
| Mem0 local embeddings pattern | `loky_embeddings.py::OllamaEmbedder` + `HybridRetriever` | نمط embeddings محلي مكيّف في ذاكرة LUNA | تفعيل صريح بـ `LOKY_EMBEDDING_PROVIDER=ollama`، وخدمة Ollama محلية ونموذج embeddings مثبت يدويًا؛ إطار Mem0 الكامل غير مستخدم |
| Ollama / local model routing | `ModelRouter` و`loky_embeddings.py` | مسارات اختيارية موجودة ومربوطة | يتطلب تشغيل Ollama وتثبيت النموذج يدويًا؛ لا يُنزّل LUNA نماذج تلقائيًا في هذه المسارات |
| OpenClaw private-target security pattern | `luna_integrations.py::_validate_mcp_url` | مكيّف داخل فحص عناوين MCP | لا يزال DNS rebinding/TOCTOU خارج حدود الحماية الحالية؛ ليس جدارًا ناريًا |

**افتراضي الصوت لم يتغير:** Faster-Whisper للإدخال وEdge TTS للإخراج. QwenCleo وVoiceTuT خيارات محسّنة للعامية المصرية بعد إعدادها محليًا؛ وجود adapter لا يعني أن أوزانها أو اعتمادياتها مثبتة على جهاز المستخدم.

## 2. تكاملات خارجية موجودة فعلًا في التطبيق

| التكامل | موضع الربط | المتطلبات/القيد |
|---|---|---|
| GitHub REST (قراءة فقط) | `IntegrationHub.tool_specs()` | مفتاح GitHub اختياري؛ لا كتابة مستودعات عبر هذه الأدوات |
| MCP (Context7/Graphify/Figma/Custom) | `MCPClient` في `luna_integrations.py` | HTTPS للخوادم البعيدة، موافقة شبكة لكل عملية، وحدود للمخرجات |
| A2A 1.0 (JSON-RPC) | `A2AClient` و`IntegrationHub` في `luna_integrations.py` | وكيل خارجي مضاف يدويًا في `integrations.json`؛ أدوات اكتشاف وإرسال نص ومتابعة مهمة | HTTPS عام؛ نفس origin للبطاقة والواجهة؛ موافقة `network` مستقلة ومربوطة بالوكيل/الرسالة/المهمة؛ مخرجات بعلامة بيانات غير موثوقة؛ لا ملفات ولا streaming ولا OAuth؛ رفض JWS غير المتحقق منه |
| A2A 1.0 (JSON-RPC) | `A2AClient` في `luna_integrations.py` | اختياري عبر `integrations.json`؛ اكتشاف Agent Card وإرسال نص ومتابعة Task؛ موافقة `network` مستقلة ومربوطة بالوكيل/الرسالة لكل عملية |
| Google Calendar | `luna_google_calendar.py` و`IntegrationHub` | OAuth read-only وملف إعداد عميل؛ اختبار OAuth حي مطلوب |
| Playwright browser | `loky_browser_agent.py` | `requirements-optional.txt` ثم Chromium؛ موافقة مركزية على الفتح والفحص والتفاعل |
| Windows UI Automation | `loky_windows_uia.py` | Windows + pywinauto؛ قراءة فقط وموافقة منفصلة |
| Windows-MCP (local endpoint) | `windows_mcp_spec()` في `luna_integrations.py` | opt-in معطل افتراضيًا؛ لا يظهر إلا عند `LUNA_WINDOWS_MCP_ENABLED=1` وعنوان loopback صريح في `LUNA_WINDOWS_MCP_URL` | لا يثبت/يشغل خادم Windows-MCP؛ MCP discovery/call كلاهما `network` + موافقة حية مرة واحدة؛ التحويلات HTTP ممنوعة؛ خادم المجتمع prerelease وينفذ على الجهاز الحقيقي خارج sandbox |
| Voice sidecars (LiveKit/Pipecat) | `modules/voice/` | خدمات اختيارية منفصلة وإصدارات Python/حزم متوافقة؛ ليست بديلًا عن مسار صوت سطح المكتب الافتراضي |

## 2.1. استكمال Scheduler والتذكيرات — OpenEidon

تم تكييف جزء من دورة حياة Scheduler داخل محرك التذكيرات المحلي، وليس تشغيل Scheduler مستقل:

| القدرة | تنفيذ LUNA | حالة الربط | حدود الأمان |
|---|---|---|---|
| Cron من خمسة حقول | `modules/learning/proactive_engine.py` | متاح؛ يدعم التعبيرات البسيطة محليًا، والتعبيرات المتقدمة عبر `croniter` الاختياري | لا ينفذ أوامر أو Prompts |
| Pause / Resume | `ProactiveEngine.pause_reminder/resume_reminder` | أداتا `pause_luna_reminder` و`resume_luna_reminder` مسجلتان في CapabilityRuntime | كل تغيير يتطلب `fs_write` وموافقة المستخدم |
| سجل الإطلاق | `history` في `reminders.json` | آخر 20 وقت إطلاق لكل تذكير | سجل محلي محدود؛ ليس سجل تنفيذ وكلاء |
| جدولة AI/Tools في الخلفية | غير مفعّلة | لا يوجد تفعيل جديد | لم يُنقل تنفيذ OpenEidon الخلفي حتى لا يتجاوز موافقة LUNA اللحظية |

## 3. ملخص مجلدات المشاريع المستوردة

هذه أعداد ملفات المراجع المنتقاة في `docs/research/imported/`، وليست عدد وحدات runtime:

| المشروع | الملفات | قرار الربط الحالي |
|---|---:|---|
| LiveKit Agents | 121 | يوجد sidecar اختياري في `modules/voice/`؛ يتطلب LiveKit credentials وخدمة مستقلة واختبارًا حيًا |
| Pipecat | 85 | يوجد sidecar WebRTC اختياري في `modules/voice/`؛ يحتاج إعداد Piper/Whisper وفحص إصدار Python |
| Agno | 76 | patterns orchestration/agents فقط؛ LUNA تستخدم `loky_agents.py` وToolAgent، لا Agno runtime |
| Holix | 68 | مهاراته ومصادره المرجعية غير محملة؛ LUNA تملك مهارات/تذكيرات/وكلاء محليين، ولا تشغّل أوامره الخاصة |
| PydanticAI | 58 | مرجع لعقود أدوات/مخططات؛ لا framework ثاني متصل بمسار التطبيق |
| Browser Use | 56 | أنماط accessibility مختارة مكيّفة داخل متصفح LUNA؛ الـREPL upstream غير مشغّل |
| LangGraph | 46 | مرجع graph orchestration؛ لا runtime ثانٍ مضاف، ومحرك مهام LUNA يظل المصدر |
| Hermes Agent | 35 | ملفات مرجعية؛ لا تشغيل daemon أو shell/REPL مستقل |
| CrewAI | 11 | نمط الوكلاء والمهام والذاكرة يقابله `loky_agents.py` وFoundation؛ لا CrewAI runtime مكرر |
| Qwen open-computer-use | 9 | مرجع للتحكم والرؤية؛ غير مفعّل لأن ذلك يتطلب نموذجًا/صلاحيات/اختبارات جهاز منفصلة |
| RealtimeSTT | 9 | تكامل اختياري في مسار الصوت، عبر `requirements-realtimestt.txt` |
| Windows-MCP | 9 | لم يتم تشغيل daemon التحكم؛ يستخدم LUNA UIA للقراءة فقط ومسارات التحكم الخاصة بها |
| Leon | 8 | patterns الذاكرة وأدوات الوكيل ممثلة في وحدات LUNA الأصلية؛ لا يتم تشغيل Leon runtime |
| Mem0 | 8 | نمط local Ollama embeddings مكيّف؛ Mem0 memory/vector framework غير مستخدم |
| OpenHands | 7 | لا يتم تشغيل agent/shell runtime مستقل؛ أدوات الكود الحالية محكومة داخل LUNA |
| pywinauto | 7 | تكامل اختياري UIA للقراءة فقط على Windows |
| Aider | 6 | بعض مهام المشروع لها أدوات LUNA (`project_symbol_map`, patch, tests)؛ لا يتم تشغيل Aider CLI أو استيراد runtime |
| OpenVoiceOS | 6 | lifecycle مهارات مختار مكيّف في `SkillRegistry`؛ لا message bus أو installer/upgrader الخاص به |
| openWakeWord | 6 | backend اختياري يتطلب ملف نموذج محلي مخصصًا؛ لا أوزان عربية مضمّنة |
| Letta | 2 | مرجع ذاكرة؛ لا إطار ذاكرة مستقل يكرر LUNA |
## 4. ما بقي مرجعًا ولماذا

هذه المشاريع لم تُشغّل كأنظمة مستقلة داخل LUNA؛ الاحتفاظ بمصدرها لا يجعلها خدمة مفعّلة:

| المصدر | السبب المحدد لعدم تشغيله كما هو |
|---|---|
| OpenEidon | 1,651 ملفًا مرجعيًا في `third_party/openeidon/`، منها 777 مصدر Python و519 اختبارًا و354 ملفًا إضافيًا (Rust/Docs/Examples/Config/Deployment/UI). 1,650 ملفًا مطابقًا لبصمات upstream؛ لا يتم استيرادها إلى Runtime أو pytest تلقائيًا. scheduler فقط تم تكييف دورة التذكير منه داخل محرك LUNA المحلي |
| LobsterAI | تطبيق Electron/React/TypeScript كامل؛ يلزم نقل معماري واسع بدل نسخ ملفاته إلى Python/PySide |
| Browser Use upstream REPL/agent loop | يعتمد على browser-harness daemon وPython REPL دائم؛ ليس sandbox ويمكنه الوصول إلى بيئة المضيف. استُخدمت أنماط محدودة في متصفح LUNA الأصلي |
| OpenHands/Hermes/Agno/LangGraph/PydanticAI/Letta وغيرها من مجلدات الاستيراد | الملفات الموجودة تحت `docs/research/imported/` مرجع ومقاطع مختارة؛ لا توجد عملية تلقائية لتحميلها أو تشغيلها. ما يطابق عقود LUNA يكيّف داخل وحداتها بدل تشغيل framework ثانٍ |
| Windows-MCP | لا يتم تضمين أو تشغيل daemon تلقائيًا؛ يوجد adapter محلي اختياري معطّل افتراضيًا لخادم يثبته ويشغله المالك يدويًا، مع `network` approval لكل اكتشاف/نداء أداة |
| openWakeWord | لا يوجد نموذج عربي جاهز لكلمة «لونا» ضمن الأصول المفحوصة؛ يلزم نموذج عربي مرخّص ومدرّب واختبار ضوضاء |
| Open Interpreter وREPLs مشابهة | تشغيل أوامر/كود عام داخل عملية التطبيق يخرق حدود الصلاحيات الحالية؛ لم يتم تفعيلها كقناة تنفيذ غير محكومة |
| Home Assistant Core | منصة أجهزة منزلية ضخمة؛ لا تُدمج كاملة بلا أجهزة وبروتوكولات وحالات استخدام محددة |
| AutoGen archived candidates | لم يتم اعتماد نسخة مؤرشفة كاعتماد runtime حديث |
| JARVIS-MARK-I / FRIDAY / VEO-x وغيرها من المشاريع غير الواضحة الترخيص أو الأولية | لا نسخ كود غير مرخّص أو تكرار غير مختبر؛ نُقل المفهوم فقط عند وجود تنفيذ LUNA مستقل واختبار |

## 5. وضع سجل القدرات الـ237

آخر مصفوفة منشورة في `docs/reports/FEATURE_TRACEABILITY_MATRIX_AR.json` سُجّلت قبل هذه الدفعة الجديدة. وتوزيعها المنشور هو:

| الحالة | العدد |
|---|---:|
| مواصفة فقط، بلا دليل كود | 115 |
| تنفيذ جزئي | 50 |
| تنفيذ يحتاج اختبار جهاز فعلي | 65 |
| يحتاج إعدادًا | 7 |
| **الإجمالي** | **237** |

هذه الأرقام لقطة المصفوفة المنشورة بتاريخ 5 ديسمبر 2026 وليست إعادة توليد بعد commits هذه المراجعة. لا تُعد هذه الدفعة وحدها سببًا لتغيير حالة نظام كامل من 60 أو عنصر من 237 إلى «مكتمل»؛ يجب تحديث المصفوفة بالأدلة الجديدة ثم إجراء اختبار/مراجعة مناسب.

## 6. ما يلزم قبل اعتبار التكاملات جاهزة على جهاز المستخدم

1. تثبيت الاعتماديات الاختيارية التي يختارها المستخدم فقط، وبناء Chromium/اختبار UIA على Windows.
2. تحديد مسارات أوزان QwenCleo وVoiceTuT محليًا ثم اختبار دقة ASR وجودة TTS بصوت مصري حقيقي.
3. اختبار Google OAuth وMCP وخدمات الشبكة بحسابات/خوادم يختارها المالك، من دون حفظ الأسرار في المستودع.
4. تشغيل اختبارات المصدر على بيئة Python مطابقة، ثم اختبار تشغيل الواجهة والبناء على Windows.
5. إعادة توليد مصفوفة تتبع القدرات بعد تحديث أدلتها؛ لا يُرفع أي سجل إلى «مكتمل» لمجرد أن اسم الوحدة موجود.

## الخلاصة

أصبحت بعض الميزات التي كانت موثقة أو مرجعية متصلة بالتطبيق الآن، وبعضها تكامل اختياري يحتاج إعدادًا محليًا. أما بقية ملفات الاستيراد والمشاريع غير المتوافقة فتبقى خارج runtime عمدًا إلى أن يوجد تكامل LUNA واضح وآمن واختبار يثبت عمله. هذا أدق من تشغيل كل مشروع خارجي داخل التطبيق أو إعلان جميع الـ237 قدرة مكتملة.


**تحديث جرد OpenEidon (5 ديسمبر 2026):** حزمة المصدر المرجعية أصبحت 1,651 ملفًا بما فيها ملف بيان LUNA المحلي. تتم مطابقة 1,650 blob من upstream حرفيًا، وتُستثنى 25 صورة/أيقونة ثنائية وملف uv.lock واحد. راجع `docs/reports/OPEN_EIDON_REFERENCE_IMPORT_AUDIT_2026-12-05_AR.md` و`third_party/openeidon/IMPORT_NOTES.md`. هذه أرقام تنظيم واستيراد، وليست عدد وحدات Runtime.


## 7. فحص حزم Office المستلهم من LobsterAI

- **موصول فعليًا:** `modules/core/loky_office_package.py` يفحص حزم OOXML محليًا وبحدود حجم وعدد أعضاء ونسبة ضغط، ويرفض المسارات غير الآمنة والحزم المعطوبة أو غير المطابقة للامتداد.
- **نقاط الربط:** `DocumentReader.read()` يفحص DOCX/XLSX/XLSM/PPTX قبل استدعاء مكتبات القراءة، و`FileSafetyInspector.inspect()` يضيف بيانات الحزمة وأسباب القراءة فقط.
- **ماكرو/توقيع/حماية/تعليقات/تغييرات متعقبة/علاقات خارجية:** تُصنّف كأسباب تمنع إعادة الكتابة بواسطة الأدوات الأساسية؛ لا تُشغّل وحدات الماكرو ولا يتم حذف هذه العناصر.
- **ما زال غير مدمج:** محررات LobsterAI الحية وواجهات Electron/React وIPC/MCP. وجود نسختها المصدرية داخل `third_party/lobsterai` لا يعني أنها جزء من Runtime LUNA؛ تطبيق LUNA الحالي Python/PySide.
- **الاختبار:** أضيف `tests/test_office_package_inspector.py`. حالة GitHub Actions تُحسم من آخر تشغيل بعد هذه الدفعة، ولا تُعتبر ناجحة قبل ظهور نتيجة خضراء.
