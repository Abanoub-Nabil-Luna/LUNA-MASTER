# خطة إغلاق القدرات على مراحل — VEIO / LUNA

> **التاريخ:** 2026-12-13 · **المصدر:** مراجعة رأس `main` بعد دمج PR #202 حتى #206.
> **العلاقة بالخارطة الأصلية:** بوابة الإغلاق الحاكمة تبقى [خارطة المراحل السبع](LUNA_SEVEN_PHASE_ROADMAP_AR.md). هذه الوثيقة تنظّم إغلاق القدرات المعمارية (حالة الجلسات، المهام الدائمة، فرق الوكلاء، العزل، الإضافات) في ست مراحل متسلسلة.
> **قاعدة التحديث:** تُحدَّث هذه الوثيقة **مع كل دمج**: كل PR يُدمج يعدّل بنود حالته في جدول مرحلته (وفي جدول الحالة الموحد إن تغيّرت) قبل الدمج أو بعده مباشرة. وثيقة تُترك قديمة تُعد فشل حوكمة، لا تفصيلًا شكليًا.
> **قاعدة الحالة:** «متأكد على جهاز» لا تُمنح إلا بنتيجة موثقة على جهاز Windows. «مُختبر على Linux» يعني اختبارات معزولة ناجحة فقط، وهو لا يساوي قبولًا.

## جدول الحالة الموحد

| القدرة | التنفيذ الفعلي (مسار حقيقي) | الحالة | ما يفصلها عن «متأكد على جهاز» |
|---|---|---|---|
| Tool Registry | `modules/core/core_foundation/veio_tool_registry.py` | مُختبر على Linux | ربط بنُتائج تشغيل حية على Windows |
| Agent Loop | `modules/core/loky_agent_loop.py` | مُختبر على Linux | ربط بنُتائج تشغيل حية على Windows |
| Agent Task Lifecycle | `modules/core/agent_task_lifecycle.py` + `tests/test_agent_task_lifecycle_persistence.py` | مُختبر على Linux | ربط بنُتائج تشغيل حية على Windows |
| Session Event Store | `modules/core/core_foundation/veio_session_event_store.py` (أحداث الجلسة في الإسقاط + أحداث حية journal-only: turn_started/completed/failed/cancelled وtool_call_started/completed/failed وsession_forked عبر `record()`؛ الربط الحي: `main.py` في send_message/on_ai_reply/on_ai_error وأحداث أدوات ToolAgent عبر `modules/workers/background.py`؛ fork كمستخدم: `fork_active_session()` في `chat_runtime.py` + أمر «افرع المحادثة»؛ إعادة البناء من الأحداث عند فقد `chat_history.json` مثبتة باختبار) | جزئي — تقدم 2026-12-13 | معيار الخروج مُثبت منطقيًا (`tests/test_chat_state_rebuild_from_events.py`: حذف/إتلاف JSON → إعادة بناء كاملة من الأحداث + JSON مشتق). المتبقي: جعل JSON مشتقًا أثناء التشغيل نفسه (قلب ترتيب persist) والتحقق على Windows |
| Background Jobs | `modules/core/core_foundation/veio_background_jobs.py` (JobStore على sqlite في `lok_data/agent_jobs.sqlite3`: تخزين حالة + checkpoints بحد 4KiB + `resume()` صريح يتطلب `idempotency_key` + `recover()` يعلّم الصفوف الموروثة `interrupted` بلا إعادة تنفيذ + `wake_on_complete` يلحق نتيجة المهمة برسالة المالك؛ `run_project_tests` قابل للاستئناف عبر `_make_pytest_job_runner` وأداة `job_resume`) | مُختبر على Linux (28 اختبارًا: `tests/test_veio_background_jobs_persistence.py` + `tests/test_veio_background_jobs.py`) | قتل العملية أثناء مهمة فعلية وإعادة تشغيل واستئناف على Windows — شرط خروج المرحلة 3 |
| الجدولة والتذكيرات | `modules/learning/proactive_engine.py` (reminders.json: one-shot/interval/daily/weekdays/Cron/RRULE/IANA/DST/run-now؛ 38 اختبارًا) | مُختبر على Linux | واجهة إدارة شاملة + سياسة catch-up قابلة للاختيار |
| Plugin Runtime والتوقيع | `modules/core/loky_plugin_runtime.py` + `modules/core/loky_plugin_signatures.py` (WASM/Eryx + Sigstore) | مُختبر على Linux | Dependency resolver وprofiles وتراجع ذري — المرحلة 6/خارج نطاق المراحل الست الحالية |
| مركز الإضافات | `modules/ui/veio_extensions_center.py` | مُختبر على Linux | قبول تفاعلي على Windows |
| التحكم الأصلي في Windows | `modules/core/loky_windows_native.py` + `loky_windows_uia.py` | مُختبر على Linux (يُخطى خارج Windows) | تشغيل فعلي على Windows (مرتبط بـIssue #2) |
| Computer Agent | `modules/core/loky_computer_agent.py` (متعدد الشاشات) | مُختبر على Linux (يُخطى خارج Windows) | تشغيل فعلي على Windows (مرتبط بـIssue #2) |
| جلسات المتصفح لكل محادثة | `modules/core/agents/luna_browser_sessions.py` + ربط `modules/services/agent_tools.py:126-175` — **PR #202 مدمج 2026-12-13** | مُختبر على Linux (11 اختبارًا معزولًا) | تنفيذ [runbook القبول](BROWSER_SESSION_LIFECYCLE_WINDOWS_ACCEPTANCE_AR.md) على Windows |
| Windows Sandbox | `modules/core/agents/luna_windows_sandbox.py` (تجهيز snapshot + `.wsb` + `stage_command`/`collect_result` + `SandboxShellRunner` opt-in عبر `LUNA_COMPUTER_SANDBOX=1` يفشل مغلقًا بلا ضيف — لا fallback للمضيف + `LogonCommand` بأمر ثابت لا يدخل XML + حد جلسة 12 ساعة) + ربط `loky_computer_agent.py` (مسارا shell يُحوّلان للضيف عند التمكين، فشل الساندبوكس = رفض) | مُختبر على Linux (اختبارات اختراق 21: `tests/test_windows_sandbox_penetration.py` تُثبت المنطق: أسرار/symlinks/حدود XML/منع استبدال السكربت/انتهاء الصلاحية/مسار الوكيل لا يلمس المضيف) | إنفاذ العزل الفعلي على جهاز Windows حقيقي (محاولة وصول للمضيف/شبكة/ذاكرة/وقت من داخل الضيف) — شرط خروج المرحلة 5 |
| Subagents | `modules/core/agents/luna_subagents.py` + `luna_agent_teams.py` (Provider registry لكل دور فوق `ModelRouter` بـpurpose مخصص + TaskBoard باعتماديات DAG + رسائل بين الوكلاء + fork من تاريخ محادثة مهذب + إيقاف/اكتشاف + مراجعة verifier إجبارية قبل إعلان الإنجاز) + `loky_parallel_agents.py` | مُختبر على Linux (10 اختبارات: `tests/test_luna_agent_teams.py`) | تشغيل فعلي على Windows بوكيلين على مزودين حقيقيين مختلفين — شرط خروج المرحلة 4 |
| تفكيك `main.py` | `main.py` (7140 سطرًا؛ قيد التفكيك عبر نمط State Owner — PRs #200/#201) | جارٍ | استكمال نقل الملكية — المرحلة 2 |
| Personality Engine | `modules/core/ui_support/luna_personality_engine.py` (ملف هوية JSON دائم: اسم/ملاحظة منشئ/عبارات ≤8/ذكريات مصرح بها ≤24 + `system_prompt_block` مستقل عن الموديل + أوامر «هويتك …») يوسّع `loky_persona.py` (المؤشرات كما هي) | مُختبر على Linux (12 اختبارًا: `tests/test_luna_personality_engine.py`) | التحقق أن الهوية ثابتة عبر تبديل موديل/مزود فعلي على Windows |
| Predictive Core | `modules/learning/predictive_core.py` (قراءة فقط فوق `AgentTaskLifecycle` و`ErrorLog`: تكرار فشل مهام ≥3، مهام blocked > 6 ساعات، مكوّن أخطاء ≥4؛ `raise_reminders` عبر `ProactiveEngine` بمعدل مرة/24 ساعة لكل مؤشر) + ربط `main.py` (`PREDICTIVE_CORE` + أوامر «التوقعات» / «التوقعات ارفعها») | مُختبر على Linux (10 اختبارات: `tests/test_predictive_core.py`) | نتائج اكتشاف حقيقية من مهام وأخطاء فعلية على Windows |

**ملاحظة على مسارات الملفات:** أسماء الملفات المسطّحة مثل `modules/core/veio_session_event_store.py` و`veio_background_jobs.py` و`loky_agents.py` هي توجيهات وحدة (13 سطرًا) نحو التنفيذ الحقيقي في `modules/core/core_foundation/` أو `modules/core/agents/`. المراجعات والأدلة يجب أن تشاور على مسار التنفيذ الفعلي.

---

## المرحلة 1 — الإغلاق والحوكمة

**الهدف:** لا بند «متوقع يعمل» في أي وثيقة — كل خانة إما «متأكد على جهاز» أو موثقة كحاجز خارجي بمسؤول محدد.

| البند | المسؤول | الحالة | الدليل/المكان |
|---|---|---|---|
| تصحيح وثيقة DeepSeek (عبارة «لم يُدمج» لـPR #202) | داخل المستودع | منجز | [DEEPSEEK_HARNESS_ADOPTION_AR.md](../research/DEEPSEEK_HARNESS_ADOPTION_AR.md) — تحديث 2026-12-13 |
| ملف حالة موحد يُحدث مع كل دمج | داخل المستودع | منجز | هذه الوثيقة |
| Runbook قبول Windows لدورة حياة المتصفح | داخل المستودع | منجز | [BROWSER_SESSION_LIFECYCLE_WINDOWS_ACCEPTANCE_AR.md](BROWSER_SESSION_LIFECYCLE_WINDOWS_ACCEPTANCE_AR.md) |
| تنفيذ runbook المتصفح على جهاز Windows | مالك + جهاز | معلق | نتيجة كل سيناريو تُسجل في الجدول داخل الـrunbook ثم تنقل لهذا الجدول |
| Issue #9 — حماية فرع `main` | مالك (يتطلب صلاحية Admin: Settings → Branches → Branch protection rules) | معلق | Issue #9 |
| Issue #2 — قبول واجهة LUNA على Windows فعلي | مالك + جهاز | معلق | Issue #2 |
| Issue #3 — اختبار مزودي الذكاء الاصطناعي بمفاتيح حقيقية | مالك (المفاتيح لا تُشارك ولا تُدخل في المستودع) | معلق | Issue #3 |
| حسم فوترة GitHub Actions (CI محجوب برسالة Billing) | مالك (خارج المستودع) | معلق | الخارطة السبع، المرحلة 1 |
| تحديث [CAPABILITY_ACTIVATION_STATUS_AR.md](../research/CAPABILITY_ACTIVATION_STATUS_AR.md) والمصفوفة بالأدلة الجديدة بعد نتائج الجهاز | داخل المستودع بعد نتائج الجهاز | معلق | المصفوفة: `docs/reports/FEATURE_TRACEABILITY_MATRIX_AR.json` |

**شرط الخروج:** الجدول أعلاه بلا خانة «معلق» بلا مسؤول وتاريخ متابعة، وكل بند جهاز له نتيجة فعلية مكتوبة.

## المرحلة 2 — الأساس: State وEvent Sourcing

**النطاق:**
- استكمال تفكيك `main.py` على نمط State Owner القائم (تابع [MAIN_STATE_OWNER_PLAN_AR.md](MAIN_STATE_OWNER_PLAN_AR.md) وقياس PR #205 المفتوح).
- توسيع `veio_session_event_store.py`: أحداث turn boundaries، استدعاءات الأدوات ونتائجها، الإلغاء، fork للمحادثات، ثم compaction وإعادة بناء الحالة من الأحداث.
- تحويل `chat_history.json` من مصدر حاكم إلى **مشتق** من سجل الأحداث.

**لماذا قبل كل ما بعدها:** بناء Agent Teams أو Persistent Jobs فوق `main.py` الحالي معناه إعادة بنائها بعد التفكيك.

**شرط الخروج:** حذف `chat_history.json` وإعادة تشغيل التطبيق يعيد بناء حالة المحادثات كاملة من الأحداث، واختبار يعيد إنتاج ذلك فعليًا.

**سجل التنفيذ:**
- **2026-12-13 — الأحداث الحية في الدفتر (تمت):** `record()` في `veio_session_event_store.py` مع أنواع turn_started/turn_completed/turn_failed/turn_cancelled وtool_call_started/completed/failed وsession_forked (أحداث journal-only لا تمس الإسقاط المتوافق مع JSON). الربط الحي: حدود turn في `send_message`/`on_ai_reply`/`on_ai_error`، وأحداث أدوات ToolAgent عبر `tool_event_listener` في `ToolAgentWorker`. `chat_history.json` ما زال المصدر — الخطوة التالية هي fork في الواجهة ثم قلب الاتجاه (الأحداث مصدرًا وJSON مشتقًا). الاختبارات: `tests/test_session_event_store_journal.py` (7).
- **2026-12-13 — fork كمستخدم + معيار الخروج مثبت (تمت على Linux):** `fork_active_session()` في `chat_runtime.py` تفرع الجلسة النشطة بنسخ رسائلها كاملة، تزامن الإسقاط أولًا ثم تسجل `session_forked` في الدفتر (فشل الدفتر لا يمنع الفرض)، وأمر «افرع المحادثة» في `main.py` مع `render_active_session`. **معيار الخروج (حذف `chat_history.json` → إعادة بناء كاملة من الأحداث) صار مثبتًا باختبار يعيد إنتاجه فعليًا:** `tests/test_chat_state_rebuild_from_events.py` (4) — JSON مفقود أو تالف → `initialize()` يسقط إلى `snapshot()` ويستعيد الجلسات والرسائل، و`persist_chats()` بعدها يكتب JSON مشتقًا. المتبقي من المرحلة: قلب ترتيب persist أثناء التشغيل (الأحداث أولًا) والتحقق على Windows.

## المرحلة 3 — المهام الدائمة (Persistent Background Jobs)

**النطاق:** تخزين حالة المهام خارج العملية · checkpoints · استعادة المهام الآمنة بعد إعادة التشغيل · آثار جانبية idempotent (منع تكرار فعل نفُذ قبل الانقطاع) · استيقاظ الوكيل عند اكتمال مهمة.

**قيد ثابت من وثيقة DeepSeek:** لا تُستعاد عمليات قد تكون نفذت آثارًا جانبية؛ تُستعاد المهام القابلة للاستئناف الآمن فقط.

**شرط الخروج:** قتل العملية أثناء مهمة، إعادة التشغيل، واستئناف المهمة بلا تكرار لأثر جانبي — مُثبت باختبار على Windows.

**سجل التنفيذ:**
- **2026-12-13 — طبقة الثبات (تمت على Linux):** `JobStore` (sqlite) داخل `veio_background_jobs.py` بنمط `AgentTaskLifecycle`؛ حقول `resumable`/`idempotency_key`/`wake_on_complete`/`checkpoint`/`params`/`resume_count` على `_JobRecord` مع persist في كل انتقال حالة. **لا auto-resume إطلاقًا:** `recover()` يعلّم الصفوف النشطة الموروثة `interrupted` فقط، والاستعادة عبر `resume(owner, job_id, runner)` الصريح للمهام `resumable=True` التي وجب عليها `idempotency_key` (`start` يفشل بـ`JOB_IDEMPOTENCY_REQUIRED` بدونه). الإغلاق الفوري (`wait=False`) يسجل `interrupted` في المخزن؛ الإغلاق المصرّف (`wait=True`) يسمح للعدّائين بsettle بحالتهم الحقيقية ويحدّث المخزن. جسر الإشعارات في `bridges.py` يقرأ النتيجة عبر `AGENT_JOBS` (مضاف لـREQUIRED) ويلحق أول 1200 حرف منها برسالة جلسة المالك عند `wake_on_complete`. أول منتج قابل للاستئناف: `run_project_tests` (pytest فقط، عبر `job_resume`). الاختبارات: `tests/test_veio_background_jobs_persistence.py` (10) + `tests/test_veio_background_jobs.py` (18).

## المرحلة 4 — فرق الوكلاء (Agent Teams)

**النطاق:** Provider registry للوكلاء الفرعيين (مزود وموديل وحدود لكل وكيل) · TaskBoard مشتركة مع اعتماديات · رسائل بين الوكلاء · fork من تاريخ المحادثة · إيقاف واكتشاف الوكلاء النشطين · مراجعة/تحقق قبل إعلان الإنجاز.

**الأساس القائم:** `luna_subagents.py` + مجلس المراجعة في `loky_agents.py` — توسيع، لا بنية جديدة.

**شرط الخروج:** مهمة موزعة على وكيلين متخصصين بموديلين مختلفين تكتمل بنتيجة مراجَعة، مُثبتة باختبار تشغيل فعلي.

**سجل التنفيذ:**
- **2026-12-13 — بنية الفرق (تمت على Linux):** `luna_agent_teams.py` فوق البنية القائمة بلا بنية جديدة: `SubagentProviderRegistry` يربط كل دور بمسار مزود/موديل عبر `ModelRouter` نفسه (purpose لكل دور في `LOKY_TASK_PROVIDER_MAP`، بلا موجّه ثانٍ ولا نسخ مفاتيح؛ وضع الخصوصية يُمرَّر لكل نداء) و`Orchestrator.bind_provider_registry` يسقط الأدوار غير المسجلة على الـllm الافتراضي. `AgentTeamBoard` (تخزين ذري في `data/state/agent_teams.json`): مهام الفريق صفوف `LunaSubagentManager` كاملة (دورة الحياة والحدود والاستئناف)، اعتماديات DAG بالبناء (الاعتمادية لمهمة سابقة فقط)، رسائل بين الوكلاء (مهذبة بحد 2000 حرف و100 رسالة)، fork من تاريخ محادثة كسياق مقيد ومهذب، `stop()` يلغي المهام غير المشغولة، `active()` لاكتشاف الوكلاء المشغولين، و**مراجعة verifier إجبارية**: حالة الفريق لا تصبح `completed` بلا مراجعة، وفشل مهمة يُسقط تابعيها (skipped) ويمنع الإعلان. الربط: `main.py` ينشئ الـregistry بـ`MODEL_ROUTER` و`_luna_allow_cloud` ويربطه بالمنسق و`INTEGRATIONS.bind_agent_providers`، و6 أدوات فريق في `luna_capability_runtime` (كلها always_confirm، والتشغيل costly). معيار الخروج مُثبت منطقيًا باختبار وكيلين على مسارين مختلفين + مراجعة (`test_exit_criterion_two_specialists_on_different_models_with_review`)؛ التنفيذ الفعلي على Windows ب مزودين حقيقيين متبقٍ للمالك. الاختبارات: `tests/test_luna_agent_teams.py` (10).

## المرحلة 5 — العزل الحقيقي (Windows Process Sandbox)

**النطاق:** إنفاذ عزل فعلي لتنفيذ الأوامر داخل sandbox مدعوم (Windows Sandbox أو بديل) · عزل ملفات وشبكة وذاكرة ووقت · فشل مغلق عند تعذر العزل · **اختبارات اختراق تُثبت أن العزل مفروض** (محاولة وصول للمضيف/الشبكة/الأسرار يجب أن تفشل).

**الحالة القائمة:** تجهيز `.wsb` فقط — لا يُسمى عزلًا، والكود نفسه يصرّح بذلك.

**شرط الخروج:** مجموعة اختبارات اختراق تنجح في منع الوصول خارج الحدود، مثبتة على جهاز Windows، قبل ربط الساندبوكس بالوكيل.

**سجل التنفيذ:**
- **2026-12-13 — تنفيذ مسار الضيف والاختراق البرمجي (تمت على Linux):** `stage_command()` يكتب `veio_task.cmd` داخل نسخة المدخلات مع sha256 في manifest (أمر واحد بسطر ≤1000 حرف، بلا أسطر متعددة، الأسرار تُرفض عمدًا — الضيف معزول الشبكة وقابل للاستهلاك). `LogonCommand` يفك الضيف على الأمر الثابت `cmd /c "C:\VEIO\Input\veio_task.cmd"` — الأمر الخام لا يدخل XML أبدًا. `collect_result()` قراءة محدودة (20 ملفًا × 256KiB، تتجاهل symlinks). `SandboxShellRunner` opt-in عبر `LUNA_COMPUTER_SANDBOX=1` يرفض إن تعذر الضيف — لا fallback للمضيف أبدًا. مدقق موسع: تلاعب Networking/Clipboard/VGpu/ProtectedClient/MemoryInMB مرفوض، ReadOnly مطبق، حد عمر جلسة 12 ساعة. الربط: `ComputerAgent` يقبل `sandbox_runner`، ومسارا shell (args وcommand) يُحوّلان للضيف عند التمكين، وفشل الساندبوكس = رفض المهمة. `tests/test_windows_sandbox_penetration.py` (21 اختبارًا) يثبت المنطق بمنع الوصول خارج الحدود بما فيه أن مسار الوكيل في وضع الساندبوكس لا يلمس `subprocess` للمضيف إطلاقًا. **الإنفاذ الفعلي على Windows يبقى شرط خروج للمالك** (run داخل Windows Sandbox حقيقي ومحاولة وصول للمضيف يجب أن تفشل).

## المرحلة 6 — التجربة: الأفاتار والشخصية والاستباق

**النطاق:** إكمال مسار الأفاتار وفق [خارطة الأفاتار](LUNA_AVATAR_MASTER_ROADMAP_AR.md) و[Issue #112](https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/issues/112) (المرحلة A مدمجة — PR #206) · Personality Engine (شخصية مستقلة عن الموديل) · Predictive Core (تنبيه استباقي فوق ProactiveEngine القائم).

**قاعدة:** هذه الطبقة فوق أنظمة المراحل 1–5؛ لا تُبدأ قبل استقرار أساسها.

**سجل التنفيذ:**
- **2026-12-13 — Personality Engine (تمت على Linux):** `modules/core/ui_support/luna_personality_engine.py` ملف هوية دائم (`lok_data/luna_personality.json`): اسم معتمد، ملاحظة المنشئ، عبارات مميزة (≤8)، ذكريات مصرح بها مستوردة من ذاكرة الحقائق (≤24) — كلها بحدود وتنظيف. `system_prompt_block()` يُلحق بـ`build_system_prompt` مع سطر صريح: الشخصية مستقلة عن الموديل والمزود. أوامر «هويتك …» (عرض/اسم/منشئك/عبارة/شيل عبارة/اربط الذاكرة/فك الربط) في مسار الأوامر مع `refresh_system_prompt` عند التغيير. يوسّع `loky_persona` (المؤشرات الأربعة كما هي — لا استبدال) مع shim توافق مسطّح على نمط المرحلة 3. الاختبارات: `tests/test_luna_personality_engine.py` (12).
- **2026-12-13 — Predictive Core (تمت على Linux):** `modules/learning/predictive_core.py` قراءة فقط فوق `AgentTaskLifecycle.events()` و`ErrorLog.tail()`: تكرار فشل مهام بنفس النمط ≥3، مهمة blocked > 6 ساعات، مكوّن أخطاء متكرر ≥4. `raise_reminders()` يرفع تذكيرًا واحدًا لكل مؤشر جديد عبر `ProactiveEngine.add_reminder` بمعدل أقصى مرة/24 ساعة (ملف حالة ذري). الربط الحي في `main.py`: `PREDICTIVE_CORE` فوق `AGENT_TASK_LIFECYCLE` وسجل `logs/loky_errors.log`، وأمرا «التوقعات» و«التوقعات ارفعها» — الاقتراحات لا تُنفذ تلقائيًا أبدًا. الاختبارات: `tests/test_predictive_core.py` (10).
- **الأفاتار — الحالة كما هي وفق [Issue #112](https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/issues/112) وخارطة الأفاتار:** المرحلة A مدمجة (PR #206). لا roadmap جديد — البنود التالية تُنفذ بتسلسل الـIssue نفسه، والمرحلة B تنتظر إقفال بنود المراحل 1–5 على الجهاز.

---

## قواعد الترتيب (بدل/اعمل)

| بدل | اعمل |
|---|---|
| إضافة قدرات سينمائية جديدة قبل إغلاق P0 | إغلاق Issues #2 و#3 و#9 أولًا |
| بدء Agent Teams فوق `main.py` الضخم | استكمال التفكيك (المرحلة 2) ثم البناء فوقه |
| بناء Event Sourcing كامل فوق الحالة الحالية دفعة واحدة | استكمال نمط State Owner ثم نقل الملكية تدريجيًا |
| تطوير «توليد `.wsb` أفضل» | اختبارات اختراق تثبت الإنفاذ (المرحلة 5) |
| دراسات مقارنة خارجية إضافية | برييف واحد لكل مشروع: «الحقيقة الواحدة المستعارة» ثم قرار تبنٍّ أو رفض |
| تحديث وثائق يدوي منفصل لكل مراجعة | تحديث بنود هذه الوثيقة مع كل PR (قاعدة التحديث أعلاه) |
