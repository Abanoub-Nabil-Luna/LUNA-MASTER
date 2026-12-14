# سجل اعتمادات الطرف الثالث — THIRD PARTY ADOPTIONS

> **هذا السجل هو الفهرس الجامع** المطلوب في خطة الدمج الرئيسية (القسم الرابع).
> التفاصيل الكاملة لكل مكوّن (المصدر، الالتزام، الحدود، الاختبارات) تبقى في سجلاتها المتخصصة المذكورة أدناه؛ هنا نربط كل مصدر خارجي بحالته الفعلية في VEIO ولطالما لا نكرر ما هو موثق.
>
> - **تاريخ التحديث:** 2026-12-14
> - **رأس main عند التدقيق:** `cff100c4f81ca3a58206301ac56196562fca26a0` (دمج PR #261)
> - **الحالات:** `مدمج ومرتبط` = كود + ربط Runtime + اختبارات (قد يبقى اختبار الجهاز الحقيقي معلقًا) · `مرجع فقط` = نسخة دراسة داخل `third_party/` بلا تشغيل · `تنفيذ أصلي` = أُعيد بناء النمط داخل VEIO بلا نسخ كود · `فجوة` = لا يوجد سجل اعتماد موثق.

## السجلات التفصيلية المرجعية

1. `docs/research/GITHUB_COMPONENTS_ADOPTED.md` — السجل التفصيلي (17 مكوّنًا).
2. `docs/research/TIER_A_OPEN_SOURCE_ADOPTION_2026-12-10_AR.md` — قرارات المستوى A (115 مواصفة).
3. `docs/research/OSS_ADOPTION_NEEDS_SETUP_2026-12-11_AR.md` — بدائل عناصر needs_setup وتراخيصها.
4. `docs/research/TRANSFER_BATCH_2026-12-13_AR.md` — ما تأكد وجوده مسبقًا وما أُضيف تشغيليًا.
5. `docs/research/VEIO_BEST_OF_GITHUB_AUDIT_2026-12-13_AR.md` — التدقيق الأشمل للمصادر.
6. `THIRD_PARTY_LICENSES/` — نصوص التراخيص المحفوظة حرفيًا.

## جدول حالة مصادر خطة الدمج الرئيسية

| # | المصدر | الحالة في VEIO | الملفات المقابلة | الترخيص |
|---|---|---|---|---|
| 1 | Microsoft UFO² | مرجع فقط + تنفيذ أصلي للفحص والتحكم عبر UIA | `third_party/ufo-reference/`، `modules/core/loky_windows_uia.py`، `modules/core/agents/loky_windows_native.py`، `modules/services/agent_tools.py`، `loky_computer_agent.py`، `veio_windows_tree.py`، `computer_control.py`، `veio_command_risk.py` | MIT (pywinauto: BSD-3) |
| 2 | Browser Use | مدمج ومرتبط + مرجع محفوظ | `third_party/browser-use/`، `loky_browser_agent.py`، `luna_browser_sessions.py`، `loky_browser_extract.py` | MIT |
| 3 | LangGraph | تنفيذ أصلي (لا اعتماد خارجي) | `luna_agent_teams.py`، `agent_task_lifecycle.py`، `veio_durable_runner.py`، `veio_task_board.py`، `veio_background_jobs.py` | غير مطبق |
| 4 | Graphiti | تنفيذ أصلي محلي | `loky_memory_graphiti.py` + `tests/test_memory_graphiti.py` | غير مطبق |
| 5 | Mem0 | تنفيذ أصلي للأنماط (Ollama embedder) | `loky_embeddings.py`، `loky_memory_mem0.py`، `loky_memory_plus.py` | Apache-2.0 |
| 6 | LiteLLM | خلفية اختيارية + دراسة | `loky_litellm_backend.py`، `provider_registry.py`، `llm_wrappers.py`، `docs/research/LITELLM_OMNIPARSER_STUDY_2026-12-08_AR.md` | MIT |
| 7 | LibreChat | فجوة: لا سجل | `veio_project_workspace.py`، `veio_artifact_workspace.py` (أصليان) | غير مطبق |
| 8 | GPT Researcher | تنفيذ أصلي (لا سجل اعتماد) | `loky_deep_research.py` + `tests/test_luna_deep_research.py` | غير مطبق |
| 9 | Microsoft MarkItDown | مرجع محفوظ + اختبار تكامل | `third_party/markitdown/`، `tests/test_markitdown_integration.py` | MIT |
| 10 | MCP Python SDK | مدمج كاعتمادية اختيارية | `requirements-plugin-runtime.txt`، `loky_mcp_client.py`، `mcp_client.py`، `gates.py` | MIT |
| 11 | TalkingHead | فجوة سجل: يوجد three.js/VRM بلا سجل تفصيلي | `modules/avatar3d/`، `luna_vrm_renderer.py`، `THIRD_PARTY_LICENSES/three-js-MIT.txt` | MIT (three.js) |
| 12 | HeadAudio | فجوة: لا أثر في المستودع | — | غير مطبق |
| 13 | APScheduler | تنفيذ أصلي (قرار عدم الاعتماد غير موثق) | `veio_durable_runner.py`، `proactive_engine.py` (croniter اختياري) | غير مطبق |

## تفصيل الحالة لكل مصدر

### 1) Microsoft UFO²
- `third_party/ufo-reference/` مرجع دراسة فقط ولا يعمل Runtime مستقلًا (قرار موثق في TRANSFER_BATCH_2026-12-13).
- **فاحص الشاشة** `LUNAWindowsUIInspector` عبر pywinauto `backend="uia"` يظل للقراءة فقط: سرد النوافذ وفحص شجرة عناصر محدودة، ومربوط بـ`IntegrationHub.tool_specs()` و`main.py::_build_agent_tools` عبر بوابة `privacy_read` المركزية (GITHUB_COMPONENTS_ADOPTED §11).
- **التحكم المنفصل موجود بالفعل** في `WindowsNativeControl` داخل `modules/core/agents/loky_windows_native.py` ومكشوف للوكيل من `modules/services/agent_tools.py`: `screen_click` و`screen_type` و`screen_focus_control` و`screen_activate_window` و`screen_window_action` و`screen_send_keys`. أفعال التغيير تتطلب تأكيد الوكيل (`always_confirm=True`)، وتجتاز موافقات الحماية المحلية ثم بوابة `app_control` المركزية عند نقطة التنفيذ؛ التحديد الغامض والعناصر المخفية/المعطلة تُرفض.
- **ما لا يزال ناقصًا:** قبول end-to-end على Windows حقيقي عبر تطبيقات فعلية، وإعادة فحص نتيجة الإجراء قبل ادعاء النجاح (النقر واختصار المفتاح لا يثبتان وحدهما أن حالة التطبيق تغيرت؛ `send_keys` يسجل `verification=not_checked`). كما أن نمط UFO الكامل HostAgent/AppAgent/Blackboard ليس بديلًا مثبتًا أو مدمجًا لمجرد وجود هذه الأدوات.

### 2) Browser Use
- تقرير ميداني 2026-12-08 يوثق سلسلة كاملة ناجحة (بوابة الأمان → Chromium headless → وكيل → Groq → CDP → استخراج JSON) — TIER_A §1.
- Playwright اعتمادية اختيارية `>=1.50,<2.0` بموقع ملف شخصي خاص بـVEIO، وحجب Service Workers ومراجعة ws/wss قبل الاتصال (GITHUB_COMPONENTS_ADOPTED §10).
- **المتبقي:** اختبار جهاز Windows حقيقي، ومسح حدود DNS rebinding/TOCTOU الموثقة.

### 3) LangGraph
- لا نسخ ولا اعتماد: بنية الفريق (AgentTeamBoard/AGENT_ORCHESTRATOR/TaskLifecycle/DurableRunner) أصلية LUNA-native.
- **الفجوة:** لا يوجد سجل يوثق قرار «تنفيذ أصلي بدل الاعتماد» ولا مقارنة StateGraph/Checkpoint/Interrupts الحالية بمفاهيم LangGraph. مطلوب وثيقة قرار.

### 4) Graphiti
- `loky_memory_graphiti.py` موجود باختباره، لكن لا إدخال في سجل التبني يحدد الحد الفاصل بين تنفيذ أصلي وأي استخدام upstream.
- **الفجوة:** توثيق القرار والحدود (SQLite المحلي مقابل Neo4j) ضمن هذا السجل.

### 5) Mem0
- تُبنى الأنماط فقط ولا يُورّد الإطار: نمط Ollama embedding المحلي منفذ أصليًا في `OllamaEmbedder` مع تحديد loopback واختبارات `test_ollama_embeddings.py` (GITHUB_COMPONENTS_ADOPTED §5).
- **المتبقي:** توثيق وضع `loky_memory_mem0.py` و`loky_memory_plus.py` في هذا السجل.

### 6) LiteLLM
- خلفية اختيارية `loky_litellm_backend.py` مع اختبار `test_litellm_backend.py`، ودراسة موثقة، و`provider_registry.py` مسجل الدومينات بعد إصلاح PR #259.
- **الفجوة:** لا سجل اعتماد يوثق الإصدار المدروس وحدود الدمج وقرار عدم جعل LiteLLM Router ثانيًا.

### 7) LibreChat
- لا أثر له في `third_party/` ولا سجلات البحث. مساحات Projects/Artifacts منفذة أصليًا (`veio_project_workspace.py`، `veio_artifact_workspace.py`).
- **الفجوة:** إن كان واجهة Projects في Frost UI ستحاكي تجربة LibreChat، يلزم سجل دراسة يشير إلى أجزاء `api/server/routes/projects.js` و`packages/data-provider` المدروسة ونمط اعتماد «تجربة مستخدم فقط».

### 8) GPT Researcher
- `loky_deep_research.py` أصلي باختباراته. لا سجل يوثق مصدر الأنماط (تقسيم الأسئلة الفرعية، الأدلة، التقرير) أو قرار عدم الاعتماد.
- **الفجوة:** وثيقة قرار ضمن هذا السجل.

### 9) Microsoft MarkItDown
- نسخة مرجعية محفوظة في `third_party/markitdown/` واختبار تكامل `test_markitdown_integration.py`، ومذكور في TRANSFER_BATCH ضمن «محولات موجودة».
- **الفجوة:** لا إدخال تفصيلي في GITHUB_COMPONENTS_ADOPTED (الإصدار المدروس، المحولات المستخدمة، قرار إبقائه محولًا إضافيًا اختياريًا).

### 10) MCP Python SDK
- اعتماد موثق (TIER-A §2 / LOKY-158): MIT، النص في `THIRD_PARTY_LICENSES/MCP-python-sdk-MIT.txt`، تحميل مؤجل من طبقة الإضافات، عميل فقط لا خادم، وكل اتصال عبر موافقات الإضافات + `gates.py` واختبارات `test_loky_mcp_client.py` و`test_windows_mcp_gate.py`.
- **المتبقي:** اختبار جهاز حقيقي لدورة حياة الجلسات الكاملة.

### 11) TalkingHead
- يوجد أساس VRM/three.js (رخصتان محفوظتان، `modules/avatar3d/`، `luna_vrm_renderer.py`، سكربت بناء VRM viewer مع اختباره).
- **الفجوة:** لا سجل اعتماد يذكر TalkingHead أو commit المصدر أو ملفات `modules/*.mjs` المدروسة، ولا وثيقة مسار Arabic/Egyptian lip-sync (Text-to-Phoneme → Viseme → توقيت). كلاهما مطلوب قبل أي ادعاء بدعم العربية.

### 12) HeadAudio
- لا أثر في المستودع أو سجلات البحث. يُفحص كمرشح اختياري فقط عند الحاجة لتقدير حركة الفم من الصوت بلا نص، ولا يصبح افتراضيًا قبل إثبات الجودة والأداء.

### 13) APScheduler
- الجدولة أصلية: `veio_durable_runner.py` + `veio_background_jobs.py` (JobStore SQLite) + `proactive_engine.py` (croniter اختياري عبر نمط OpenEidon — GITHUB_COMPONENTS_ADOPTED §9).
- **الفجوة:** توثيق قرار «لا APScheduler كاعتمادية» ومقارنة صريحة بقدرات DataStores/Triggers/missed-run policy.

## القواعد الحاكمة (مكررة من خطة الدمج لمنع الانزلاق)

1. لا يُعد أي مصدر منقولًا إلا بـ: استيراد ناجح + توافق Python/Windows + اختبار + ربط Runtime فعلي + ظهور للمستخدم إن كان مرئيًا + عمله مع الصلاحيات والذاكرة الموحدة + عدم تكرار وظيفة موجودة.
2. لا نظام مكرر: Router واحد، Registry واحد، Runtime واحد، ذاكرة موحدة واحدة، شخصية واحدة، Computer Control موحد واحد.
3. كل استدعاء أداة (خارجيًا أو MCP) يمر عبر بوابة الصلاحيات المركزية؛ الفشل يفشل مغلقًا.
4. حالة `verified` لا تُمنح إلا بتشغيل موثق على جهاز Windows الحقيقي — وجود الكود لا يثبت شيئًا.

## الفجوات ذات الأولوية (تغذية راجعة لخطة الدمج)

| الأولوية | الفجوة |
|---|---|
| 1 | سجلات قرار مفقودة للمصادر 3 و4 و6 و8 و13 (تنفيذ أصلي بلا توثيق سبب/حدود) |
| 2 | سجل TalkingHead + خطة Arabic/Egyptian lip-sync (مصدر 11) |
| 3 | سجل MarkItDown التفصيلي (مصدر 9) وإدخال LibreChat أو وثيقة استبعاد (مصدر 7) |
| 4 | فحص HeadAudio أول مرة عند الحاجة (مصدر 12) |
| 5 | تحديث المصفوفة الآلية لربط الأدلة الميدانية (مثل LOKY-151) بسجلاتها |
