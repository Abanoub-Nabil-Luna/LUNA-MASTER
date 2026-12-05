# تقرير تنظيم مستودع LUNA-MASTER ومصدر الاستيرادات

**التاريخ:** 5 ديسمبر 2026  
**المستودع:** `Abanoub-Nabil-Luna/LUNA-MASTER`  
**الفرع المستهدف:** `main`  
**رأس main قبل هذه المراجعة:** `6de23314f432c388d353ad54a3bdf203a0ca9113`

## 1. الملخص التنفيذي

تمت مراجعة شجرة المشروع ومراجع GitHub السابقة ومسارات الاستيراد المعتمدة، ثم توحيد أماكن التوثيق والمراجع الخارجية وفصل مشروع LOK القديم عن تشغيل LUNA. الهدف من النقل لم يكن جمع أكبر عدد من الملفات، بل جعل كل ملف في طبقة واضحة: تشغيل LUNA، اختبارات، توثيق، مرجع خارجي، أو أرشيف تاريخي.

**القاعدة الناتجة:** لا يصبح ملف upstream جزءًا من تشغيل LUNA لمجرد وجوده في المستودع. التنفيذ النشط يبقى في وحدات LUNA وتُثبت فائدته باختبارات وموافقة الصلاحيات.

## 2. التغييرات الهيكلية التي نُفذت

| من | إلى / الإجراء | السبب |
|---|---|---|
| `LOK/` في جذر المستودع | `legacy/LOK/` | مجلد LOK يحتوي تطبيقًا مستقلًا قديمًا (main.py/spec/modules/tests/docs)، وليس وحدة فرعية من LUNA. فحص نقطة تشغيل LUNA لم يجد استيرادًا له؛ نقلناه كاملًا للحفاظ عليه ومنع اختلاط التطبيقين. |
| `README_AR.md` في الجذر | `legacy/README_LOK_AR.md` | محتواه يشرح تطبيق LOK القديم وإعداداته وملفاته، ولا يطابق نقطة دخول LUNA الحالية. حُفظ بدل حذفه. |
| `third_party/browser-use-upstream/` | دُمجت بياناته الفريدة في `third_party/browser-use/UPSTREAM.md` ثم أزيل المجلد المكرر | تمت مقارنة Git blob/tree SHAs: 26 مدخلًا أعلى المجلد متطابقًا، ومجلدات المصدر الفرعية متطابقة. بقي Snapshot واحد من 148 ملفًا مع LICENSE وUPSTREAM وLUNA_IMPORT_NOTES؛ أُضيفت معلومة IMPORT_MANIFEST إلى سجل المصدر الموحد. |
| `aiohttp/` | أزيل من الشجرة الحالية | احتوى أربعة ملفات امتداد ثنائية فقط من نوع `cp314-win_amd64.pyd`، دون حزمة Python مكتملة أو مسار اعتماد في متطلبات LUNA. تثبيت الاعتمادية يتم عبر pip، ولا ينبغي حفظ ملفات ثنائية مرتبطة بإصدار Python/Windows في جذر المصدر. |
| `audit_log.jsonl` و`chat_history.json` و`lok_config.json` | أزيلت نسخها المتتبعة من الشجرة الحالية | ملفات حالة تشغيل/محادثات/إعدادات محلية وليست مصدرًا برمجيًا. كانت مستثناة بالفعل في `.gitignore` لكنها ظلت متتبعة. لم ننسخ محتواها إلى مجلد آخر. |
| `logs/` و`backups/` | أزيلت مجلدات السجلات والنسخ التشغيلية من الشجرة الحالية | بيانات ناتجة من التشغيل ونسخ من `lok_data/` و`study_data/`؛ لا ينبغي أن تُعامل كمكونات مصدر أو تُحزم في المستودع. أضيفت أنماط تجاهل صريحة لـ`backups/` وملفات `.pyd`. |

### ملفات تعمدنا إبقاءها في موضعها

- `group_features.json` بقي في جذر المستودع؛ فحص `main.py` وجد أنه يُقرأ فعليًا من مسار المشروع. نقله كان سيكسر مسار تحميل قائمًا.
- `main.py` و`lok_ui_kit.py` و`luna_design/` و`modules/` و`tests/` و`data/catalogs/` و`assets/` بقيت في مواقعها الحالية.
- `THIRD_PARTY_LICENSES/` بقي منفصلًا عن `third_party/`: الأول نصوص تراخيص للمكونات المتكيفة/الاختيارية، والثاني نسخ ومراجع المصدر الخارجي.

## 3. الملفات الخارجية: من أين جاءت وأين وُضعت ولماذا

### أ. نسخ خارجية أوسع

| المشروع الأصلي | المسار | ما نُقل | لماذا |
|---|---|---|---|
| [Browser Use](https://github.com/browser-use/browser-use) | `third_party/browser-use/` | Snapshot من 148 ملفًا، commit `f109c3840bbbc707277928d5ffc0b3d3626f261b`، بترخيص MIT | للمقارنة مع CDP وإدارة التبويبات وAccessibility Tree. لم نشغل REPL الأصلي لأنه ليس Sandbox. |
| [OpenEidon](https://github.com/Yelt-sk/OpenEidon) | `third_party/openeidon/` | حزمة منتقاة واختبارات؛ إحدى دفعات الاستيراد حفظت 375 ملفًا، مع Apache-2.0 وNOTICE | مرجع لمقارنة الوكلاء والقنوات والجدولة والذاكرة والأدوات. لم ننقل محركه أو أدوات shell/REPL إلى التشغيل. |
| [LobsterAI](https://github.com/netease-youdao/LobsterAI) | `third_party/lobsterai/` | وحدات منتقاة من agent/browser/computer-use/permissions/skills/scheduler مع MIT | دراسة تنظيم الوكلاء والمهارات؛ بقي مرجعًا لأن التنفيذ upstream مبني على Electron/TypeScript. |
| [QwenCleo-ASR](https://github.com/MohammedAly22/QwenCleo-ASR) | `third_party/QwenCleo-ASR/` | Python inference/normalization/streaming/CLI وModel Card مع Apache-2.0 | مرشح لتحسين ASR المصري؛ لا أوزان مرفقة ولا تفعيل افتراضي قبل benchmark وقياس موارد الجهاز. |
| [VoiceTuT-TTS](https://github.com/MohammedAly22/VoiceTuT-TTS) | `third_party/VoiceTuT-TTS/` | inference engine وتطبيع العربية وسجل المتحدثين وCLI مع Apache-2.0 | مرجع لصوت مصري محلي؛ لا أوزان أو تسجيلات مرجعية مرفقة، ويحتاج OmniVoice/PyTorch. |
| [MarkItDown](https://github.com/microsoft/markitdown) | `third_party/MarkItDown/` | README وLICENSE | الاحتفاظ بالتوثيق والترخيص للمراجعة؛ ليس نسخة تشغيل كاملة. |

### ب. مقتطفات مصدرية محفوظة للمراجعة

كل المسارات التالية تحت `docs/research/imported/`، ولذلك هي **مرجع فقط** ما لم يذكر عمود التكييف أدناه تنفيذًا مستقلًا في LUNA:

| المشروع | المجلد | ما الذي احتُفظ به / سبب المراجعة |
|---|---|---|
| Agno | `agno/` | نمط منصة الوكلاء وإدارة دورة التشغيل |
| Aider | `aider/` | repomap وlint وفصل architect/coder؛ Apache-2.0 |
| Browser Use | `browser-use/` | أجزاء agent/browser/MCP/auth للمقارنة |
| Hermes Agent | `hermes-agent/` | periodic scheduler وsubagent lifecycle وskill bundles؛ MIT |
| Holix | `holix/` | مهارات subagents وSDD والتشخيص والجدولة والإضافات؛ MIT |
| LangGraph | `langgraph/` | state graph وPregel/runner/channel references |
| Letta | `letta/` | agent harness وذاكرة مستمرة وقنوات |
| LiveKit Agents | `livekit-agents/` | real-time agent/audio pipeline |
| Mem0 | `mem0/` | موصلات الذاكرة وOllama embedding pattern؛ Apache-2.0 |
| OpenHands | `openhands/` | مهارات تطوير وE2E وعزل العمل؛ MIT |
| openWakeWord | `openwakeword/` | wake-word engine source؛ الكود Apache-2.0، والأوزان لها ترخيص CC BY-NC-SA منفصل ولم تُنقل |
| Pipecat | `pipecat/` | processors وpipeline وtransports للصوت/الوقت الحقيقي |
| Pydantic AI | `pydantic-ai/` | عقود النماذج والأدوات |
| pywinauto | `pywinauto/` | UIA wrappers وعناصر التحكم؛ BSD-3-Clause |
| Qwen Open Computer Use | `qwen-open-computer-use/` | driver/session/actions؛ مكونات upstream لها تراخيص متعددة |
| RealtimeSTT | `realtimestt/` | مسارات ASR والالتقاط؛ Apache-2.0 |
| Windows-MCP | `windows-mcp/` | UIA والتحكم في Windows؛ MIT |

ملفات README والتراخيص ومقتطفات المصدر داخل كل مجلد توضح حدود النسخة. لم يتم تحويل هذه المراجع تلقائيًا إلى import path أو إضافتها كلها إلى `requirements.txt`.

## 4. ما استفاد منه LUNA فعليًا

| المصدر | وحدة LUNA النهائية | ما الذي تم اعتماده ولماذا |
|---|---|---|
| Mem0 | `modules/core/loky_embeddings.py::OllamaEmbedder` | إعادة تنفيذ نمط embeddings محلي عبر Ollama بشكل opt-in، loopback-only، بلا تنزيل تلقائي، مع fallback معجمي. تجنبنا إطار Mem0 واعتمادياته الواسعة. |
| Browser Use | `modules/core/loky_browser_agent.py` | Adapter Playwright مستقل يستخدم ملف Chromium معزولًا وبوابة LUNA وفاحص URL/SSRF؛ لم نربط REPL أو MCP/cloud الخاص بالمصدر. |
| OpenEidon | `modules/core/loky_agents.py` | استلهام أدوار debugger/fact-checker/security/code-reviewer/architect/tutor وغيرها، لكن التنفيذ يمر عبر Orchestrator وأدوات LUNA الحالية. |
| OpenEidon apply_patch | `modules/core/loky_patch.py` | تنفيذ ثالث مستقل وآمن لتطبيق unified diff: جذر مشروع محدود، رفض traversal/symlink/الملفات الحساسة، تحقق hunks، موافقة `fs_write`، backup وكتابة ذرية. |
| pywinauto | `modules/core/loky_windows_uia.py` | فحص UI Automation للقراءة فقط وإخفاء حقول النص/الأسرار؛ لم تُنقل وظائف الضغط والكتابة. |
| Gladiator07/JARVIS | `modules/core/luna_google_calendar.py` و`modules/core/luna_integrations.py` | Adapter Google Calendar للقراءة فقط، مع OAuth scope محدود وموافقة شبكة، بدل نقل ملف JARVIS كما هو. الترخيص محفوظ في `THIRD_PARTY_LICENSES/Gladiator07-JARVIS-MIT.txt`. |
| Nixtla StatsForecast | `modules/core/luna_forecasting.py` | استخدام اختياري مع تسجيل Apache-2.0 في `THIRD_PARTY_LICENSES/StatsForecast-LICENSE.txt`. |

التفاصيل والاختبارات: `docs/research/GITHUB_COMPONENTS_ADOPTED.md`، `docs/reports/OPEN_EIDON_ADAPTATION_BATCH_2026-12-05_AR.md`، و`docs/research/JARVIS_FILE_IMPORT_COMPARISON_AR.md`.

## 5. التحقق من المكان والسلامة

- تمت مطابقة محتويات نسختي Browser Use المتكررتين ببصمات Git؛ بقيت نسخة كاملة واحدة في المسار الكانوني.
- لم ننقل `group_features.json` لأن `main.py` يقرأه من الجذر.
- فصل LOK القديم كان نقلًا محافظًا للشجرة كاملة؛ لم نخلط ملفاته مع وحدات LUNA الحالية.
- ملفات السجلات والمحادثات والتهيئة والنسخ الاحتياطية لم تُعدّل محتوياتها أو تُدمج في ملفات مصدر؛ أزيل تتبعها من النسخة الحالية لأنها حالة تشغيل محلية.
- ملفات `.pyd` المحذوفة كانت امتدادات CPython 3.14/Windows x64 وليست حزمة مكتملة أو اعتمادًا مدرجًا في متطلبات LUNA.
- تم تحديث فهارس `docs/README.md` و`docs/research/README.md` و`third_party/README.md` و`README.md` حتى تكون نقطة الدخول واضحة.
- تم تصحيح تناقضات حالة PRD وموسوعة VEIO: الـPRD وسجل قرارات المالك هما المرجعان الحاليان، وملف فجوات VEIO القديم موسوم الآن كلقطة تاريخية.

## 6. نتائج الاختبار والحدود المتبقية

آخر نجاح كامل موثق قبل دورة الاستيراد الحالية: **1,157/1,157** في PR #62 بتاريخ 5 ديسمبر 2026. بعد دمج الترتيب، تشغيل Windows CI للـPR #64 (run `47545669625`) اجتاز خطوة `Guard against tracked runtime state` لكنه فشل أثناء جمع الاختبارات بسبب `SyntaxError` في بداية `modules/core/loky_providers.py` و`modules/core/lok_model_router.py` (علامة فتح docstring مفقودة في الملفين). نتج عن ذلك 4 أخطاء collection في `test_latency.py` و`test_model_router.py` و`test_phase1_core.py` و`test_router_images.py`، قبل بدء تنفيذ الاختبارات فعليًا. إصلاح السطرين موجود في [PR #65](https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/pull/65)، وإعادة CI عليه جارية وقت إعداد هذا التقرير؛ لذلك لم يُعلن نجاح كامل جديد. كما تعذر رفع ملف النتائج التشخيصي بسبب بلوغ حصة تخزين Artifacts في GitHub Actions. بعض تشغيلات push الإضافية أُلغيت تلقائيًا بسبب تحديثات main المتتابعة وإعداد cancel-in-progress.

هذه المراجعة تتحقق من تنظيم المسارات وبصمات النسخ والتوثيق وروابط المصدر. لا تثبت وحدها تشغيل جميع المشاريع الخارجية أو تكامل جميع الميزات على جهاز Windows حقيقي.

## 7. ملاحظة مهمة عن تاريخ Git

حذف ملفات البيانات من الشجرة الحالية لا يمحو نسخها من commits السابقة أو Git objects غير المرتبطة. Issue #10 ما زالت مفتوحة لطلب GitHub Support لإزالة cached views وتنظيف التاريخ، ويجب إضافة مسارات `backups/` وملفات الحالة التي أزيلت الآن إلى قائمة المسارات التاريخية المطلوب فحصها. لم نعد كتابة تاريخ `main` في هذه العملية.
