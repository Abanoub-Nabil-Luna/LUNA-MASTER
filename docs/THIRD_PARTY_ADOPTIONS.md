# سجل اعتمادات الطرف الثالث — THIRD PARTY ADOPTIONS

> **هذا السجل هو الفهرس الجامع** المطلوب في خطة الدمج الرئيسية (القسم الرابع).
> التفاصيل الكاملة لكل مكوّن (المصدر، الالتزام، الحدود، الاختبارات) تبقى في سجلاتها المتخصصة المذكورة أدناه؛ هنا نربط كل مصدر خارجي بحالته الفعلية في VEIO ولطالما لا نكرر ما هو موثق.
>
> - **تاريخ التحديث:** 2026-12-14 (تحديث الدفعة 2: إغلاق فجوات سجلات القرار)
> - **رأس main عند التدقيق:** `cff100c4f81ca3a58206301ac56196562fca26a0` (دمج PR #261)
> - **الحالات:** `مدمج ومرتبط` = كود + ربط Runtime + اختبارات (قد يبقى اختبار الجهاز الحقيقي معلقًا) · `مرجع فقط` = نسخة دراسة داخل `third_party/` بلا تشغيل · `تنفيذ أصلي` = أُعيد بناء النمط داخل VEIO بلا نسخ كود · `فجوة` = لا يوجد سجل اعتماد موثق.

## السجلات التفصيلية المرجعية

1. `docs/research/GITHUB_COMPONENTS_ADOPTED.md` — السجل التفصيلي (17 مكوّنًا).
2. `docs/research/TIER_A_OPEN_SOURCE_ADOPTION_2026-12-10_AR.md` — قرارات المستوى A (115 مواصفة).
3. `docs/research/OSS_ADOPTION_NEEDS_SETUP_2026-12-11_AR.md` — بدائل عناصر needs_setup وتراخيصها.
4. `docs/research/TRANSFER_BATCH_2026-12-13_AR.md` — ما تأكد وجوده مسبقًا وما أُضيف تشغيليًا.
5. `docs/research/VEIO_BEST_OF_GITHUB_AUDIT_2026-12-13_AR.md` — التدقيق الأشمل للمصادر.
6. `docs/research/ADOPTION_DECISIONS_NATIVE_AND_OPTIONAL_2026-12-14_AR.md` — **(دفعة 2)** سجلات قرار المصادر 3، 4، 5، 6، 7، 8، 12، 13.
7. `docs/research/TALKINGHEAD_ADOPTION_AND_EGYPTIAN_LIPSYNC_PLAN_2026-12-14_AR.md` — **(دفعة 2)** سجل TalkingHead وخطة الـlip-sync المصري.
8. `docs/research/BROWSER_USE_SECURITY_CONTRACT_2026-12-14_AR.md` — **(دفعة 2)** عقد أمان المتصفح.
9. `THIRD_PARTY_LICENSES/` — نصوص التراخيص المحفوظة حرفيًا.

## جدول حالة مصادر خطة الدمج الرئيسية

| # | المصدر | الحالة في VEIO | الملفات المقابلة | الترخيص |
|---|---|---|---|---|
| 1 | Microsoft UFO² | مرجع فقط + تنفيذ أصلي لطبقة UIA | `third_party/ufo-reference/`، `modules/core/loky_windows_uia.py`، `loky_computer_agent.py`، `veio_windows_tree.py`، `computer_control.py`، `veio_command_risk.py` | MIT (pywinauto: BSD-3) |
| 2 | Browser Use | مدمج ومرتبط + مرجع محفوظ + **عقد أمان موثق (دفعة 2)** | `third_party/browser-use/`، `loky_browser_agent.py`، `luna_browser_sessions.py`، `loky_browser_extract.py` | MIT |
| 3 | LangGraph | تنفيذ أصلي — **سجل قرار موثق (دفعة 2)** | `luna_agent_teams.py`، `agent_task_lifecycle.py`، `veio_durable_runner.py`، `veio_task_board.py`، `veio_background_jobs.py` | غير مطبق |
| 4 | Graphiti | Adapter اختياري — **سجل قرار موثق (دفعة 2)** | `modules/core/memory/loky_memory_graphiti.py` + `tests/test_memory_graphiti.py` | Apache-2.0 |
| 5 | Mem0 | اعتماد مزدوج موثق (نمط أصلي + طبقة اختيارية) — **سجل قرار (دفعة 2)** | `loky_embeddings.py`، `modules/core/memory/loky_memory_mem0.py`، `loky_memory_factory.py` | Apache-2.0 |
| 6 | LiteLLM | جسر اختياري داخل ModelRouter — **سجل قرار موثق (دفعة 2)** | `modules/core/providers/loky_litellm_backend.py`، `provider_registry.py`، `llm_wrappers.py` | MIT |
| 7 | LibreChat | قرار مرجعي مبدئي — **موثق (دفعة 2)** | `veio_project_workspace.py`، `veio_artifact_workspace.py` (أصليان) | غير مطبق |
| 8 | GPT Researcher | تكييف أنماط موثق — **سجل قرار (دفعة 2)** | `loky_deep_research.py` + `tests/test_luna_deep_research.py` | غير مطبق |
| 9 | Microsoft MarkItDown | مرجع محفوظ + اختبار تكامل | `third_party/markitdown/`، `tests/test_markitdown_integration.py` | MIT |
| 10 | MCP Python SDK | مدمج كاعتمادية اختيارية | `requirements-plugin-runtime.txt`، `loky_mcp_client.py`، `mcp_client.py`، `gates.py` | MIT |
| 11 | TalkingHead | مرجع معماري بتنفيذ أصلي — **سجل + خطة عربية (دفعة 2)** | `modules/avatar3d/`، `modules/core/ui_support/luna_vrm_renderer.py`، `THIRD_PARTY_LICENSES/three-js-MIT.txt` | MIT (three.js) |
| 12 | HeadAudio | استبعاد مؤقت — **موثق (دفعة 2)** | — | غير مطبق |
| 13 | APScheduler | لا اعتماد — **سجل قرار موثق (دفعة 2)** | `veio_durable_runner.py`، `veio_background_jobs.py`، `proactive_engine.py` (croniter اختياري) | غير مطبق |

## تفصيل الحالة لكل مصدر

### 1) Microsoft UFO²
- `third_party/ufo-reference/` مرجع دراسة فقط ولا يعمل Runtime مستقلًا (قرار موثق في TRANSFER_BATCH_2026-12-13).
- الطبقة المنفذة فعليًا: pywinauto `backend="uia"` عبر `LUNAWindowsUIInspector` — فحص للقراءة فقط (نوافذ + عناصر محدودة)، مربوط بـ`IntegrationHub.tool_specs()` و`main.py::_build_agent_tools` ويمر عبر بوابة `privacy_read` المركزية (GITHUB_COMPONENTS_ADOPTED §11).
- **المتبقي:** أوامر الكتابة/النقر عبر بوابة الصلاحيات، نمط HostAgent/AppAgent والـBlackboard، واختبار جهاز Windows حقيقي.

### 2) Browser Use
- تقرير ميداني 2026-12-08 يوثق سلسلة كاملة ناجحة (بوابة الأمان → Chromium headless → وكيل → Groq → CDP → استخراج JSON) — TIER_A §1.
- Playwright اعتمادية اختيارية `>=1.50,<2.0` بموقع ملف شخصي خاص بـVEIO، وحجب Service Workers ومراجعة ws/wss قبل الاتصال (GITHUB_COMPONENTS_ADOPTED §10).
- **(دفعة 2)** عقد الأمان الإلزامي (لا Python حر من النموذج، ملف تعريف خاص، توقف عند تسجيل الدخول، مجلد تنزيل معتمد) موثق في `BROWSER_USE_SECURITY_CONTRACT_2026-12-14_AR.md` مع جدول فجوتي اختبار: توقف عند تسجيل الدخول، ومجلد التنزيل المعتمد.
- **المتبقي:** اختبارا العقد الجديدان + اختبار جهاز Windows حقيقي.

### 3) LangGraph → انظر سجل القرار (دفعة 2)
تنفيذ أصلي فوق `foundation.tasks`: Checkpoint لكل خطوة، idempotency، مصالحة صريحة بلا إعادة تلقائية، dead-letter، pause/resume/cancel. **القرار:** لا اعتمادية. **المتبقي:** ربط Agent Teams كاملًا بالـRunner (دفعة كود).

### 4) Graphiti → انظر سجل القرار (دفعة 2)
Adapter اختياري صريح (`LOKY_MEMORY_BACKEND=graphiti`، Neo4j محلي صريح، لا شبكة افتراضيًا) عبر مصنع الذاكرة الموحد. شبكة المعرفة الدائمة (الدفعة 6 من الخطة) تبني جداول SQLite أصلية.

### 5) Mem0 → انظر سجل القرار (دفعة 2)
اعتماد مزدوج: نمط Ollama embedder أصلي + طبقة `mem0ai` اختيارية بإعداد محلي صارم (Ollama + FAISS محلي). كلتاهما خلف مصنع الذاكرة الموحد — لا ذاكرة ثانية.

### 6) LiteLLM → انظر سجل القرار (دفعة 2)
جسر اختياري (`LOKY_PROVIDER_BACKEND=litellm`) كآخر احتياط في ProviderRouter؛ لا Router ثانٍ؛ telemetry معطلة؛ `enterprise/` غير مستورد؛ حدود الترخيص موثقة في ترويسة الملف.

### 7) LibreChat → انظر سجل القرار (دفعة 2)
قرار مرجعي مبدئي: عقود البيانات وتجربة المستخدم فقط، لا نقل React/Node إلى PySide. أي عمل فعلي على واجهة Projects يستلزم وثيقة دراسة تفصيلية تُحدَّث هنا.

### 8) GPT Researcher → انظر سجل القرار (دفعة 2)
تكييف أنماط موثق في ترويسة `loky_deep_research.py` نفسها: يعيد استخدام WebIntelligence والصلاحيات المركزية، بلا استيراد أي Runtime خارجي، بحدود صريحة في الكود.

### 9) Microsoft MarkItDown
- نسخة مرجعية محفوظة في `third_party/markitdown/` واختبار تكامل `test_markitdown_integration.py`، ومذكور في TRANSFER_BATCH ضمن «محولات موجودة».
- **المتبقي:** إدخال تفصيلي في GITHUB_COMPONENTS_ADOPTED (الإصدار المدروس، المحولات المستخدمة، قرار إبقائه محولًا إضافيًا اختياريًا).

### 10) MCP Python SDK
- اعتماد موثق (TIER-A §2 / LOKY-158): MIT، النص في `THIRD_PARTY_LICENSES/MCP-python-sdk-MIT.txt`، تحميل مؤجل من طبقة الإضافات، عميل فقط لا خادم، وكل اتصال عبر موافقات الإضافات + `gates.py` واختبارات `test_loky_mcp_client.py` و`test_windows_mcp_gate.py`.
- **المتبقي:** اختبار جهاز حقيقي لدورة حياة الجلسات الكاملة.

### 11) TalkingHead → انظر السجل وخطة العربية (دفعة 2)
مرجع معماري بتنفيذ أصلي: عارض VRM محلي بتحميل مؤجل (`luna_vrm_renderer.py`)، Three.js مدمج، مخزن موديل خاص، MotionEngine + معايرة 52 قناة ARKit. خطة الـlip-sync المصري موثقة بخمس خطوات واختبارات إلزامية. **القاعدة:** Widget أفاتار واحد فقط. **المتبقي:** ملف LUNA GLB/VRM نهائي + القبول البصري.

### 12) HeadAudio → انظر سجل القرار (دفعة 2)
استبعاد مؤقت موثق: لا حاجة قائمة اليوم (WordBoundary + WhisperX يغطيان المسار)، ويُفحص فقط عند الحاجة لعمل فيزييمات من الصوت بلا نص، بقياس دقة مقارن على عينات مصرية.

### 13) APScheduler → انظر سجل القرار (دفعة 2)
لا اعتماد: persistence عبر JobStore SQLite، والمصالحة الصريحة بلا استئناف تلقائي (أضيق أمنًا من missed-run policy التلقائية). **المتبقي:** واجهة Scheduler UI كاملة على TaskBoard.

## القواعد الحاكمة (مكررة من خطة الدمج لمنع الانزلاق)

1. لا يُعد أي مصدر منقولًا إلا بـ: استيراد ناجح + توافق Python/Windows + اختبار + ربط Runtime فعلي + ظهور للمستخدم إن كان مرئيًا + عمله مع الصلاحيات والذاكرة الموحدة + عدم تكرار وظيفة موجودة.
2. لا نظام مكرر: Router واحد، Registry واحد، Runtime واحد، ذاكرة موحدة واحدة، شخصية واحدة، Computer Control موحد واحد.
3. كل استدعاء أداة (خارجيًا أو MCP) يمر عبر بوابة الصلاحيات المركزية؛ الفشل يفشل مغلقًا.
4. حالة `verified` لا تُمنح إلا بتشغيل موثق على جهاز Windows الحقيقي — وجود الكود لا يثبت شيئًا.

## الفجوات ذات الأولوية (بعد الدفعة 2)

| الأولوية | الفجوة |
|---|---|
| 1 | فك حجب CI (T0.1 من الخريطة الرئيسية) — شرط لكل PR كود قادم |
| 2 | اختبارا عقد المتصفح المفقودان: توقف عند تسجيل الدخول، ومجلد التنزيل المعتمد (عقد دفعة 2) |
| 3 | إدخال MarkItDown التفصيلي في GITHUB_COMPONENTS_ADOPTED (المصدر 9) |
| 4 | اختبارات الجهاز الحقيقي المعلقة عبر كل السجلات (Graphiti/Neo4j، mem0/Ollama، MCP، UIA، lip-sync مصري) |
| 5 | ملف LUNA GLB/VRM نهائي + القبول البصري للأفاتار |
