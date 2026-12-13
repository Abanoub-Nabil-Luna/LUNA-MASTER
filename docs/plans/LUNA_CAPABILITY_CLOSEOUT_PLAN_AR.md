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
| Session Event Store | `modules/core/core_foundation/veio_session_event_store.py` (أحداث الجلسة في الإسقاط + أحداث حية journal-only: turn_started/completed/failed/cancelled وtool_call_started/completed/failed وsession_forked عبر `record()`؛ الربط الحي: `main.py` في send_message/on_ai_reply/on_ai_error وأحداث أدوات ToolAgent عبر `modules/workers/background.py`) | جزئي — تقدم 2026-12-13 | أحداث turn/tool/fork تُسجل الآن حيًا (`tests/test_session_event_store_journal.py`)؛ المتبقي: fork كمسار مستخدم في الواجهة، وتحويل `chat_history.json` إلى مشتق من الأحداث |
| Background Jobs | `modules/core/core_foundation/veio_background_jobs.py` (JobStore على sqlite في `lok_data/agent_jobs.sqlite3`: تخزين حالة + checkpoints بحد 4KiB + `resume()` صريح يتطلب `idempotency_key` + `recover()` يعلّم الصفوف الموروثة `interrupted` بلا إعادة تنفيذ + `wake_on_complete` يلحق نتيجة المهمة برسالة المالك؛ `run_project_tests` قابل للاستئناف عبر `_make_pytest_job_runner` وأداة `job_resume`) | مُختبر على Linux (28 اختبارًا: `tests/test_veio_background_jobs_persistence.py` + `tests/test_veio_background_jobs.py`) | قتل العملية أثناء مهمة فعلية وإعادة تشغيل واستئناف على Windows — شرط خروج المرحلة 3 |
| الجدولة والتذكيرات | `modules/learning/proactive_engine.py` (reminders.json: one-shot/interval/daily/weekdays/Cron/RRULE/IANA/DST/run-now؛ 38 اختبارًا) | مُختبر على Linux | واجهة إدارة شاملة + سياسة catch-up قابلة للاختيار |
| Plugin Runtime والتوقيع | `modules/core/loky_plugin_runtime.py` + `modules/core/loky_plugin_signatures.py` (WASM/Eryx + Sigstore) | مُختبر على Linux | Dependency resolver وprofiles وتراجع ذري — المرحلة 6/خارج نطاق المراحل الست الحالية |
| مركز الإضافات | `modules/ui/veio_extensions_center.py` | مُختبر على Linux | قبول تفاعلي على Windows |
| التحكم الأصلي في Windows | `modules/core/loky_windows_native.py` + `loky_windows_uia.py` | مُختبر على Linux (يُخطى خارج Windows) | تشغيل فعلي على Windows (مرتبط بـIssue #2) |
| Computer Agent | `modules/core/loky_computer_agent.py` (متعدد الشاشات) | مُختبر على Linux (يُخطى خارج Windows) | تشغيل فعلي على Windows (مرتبط بـIssue #2) |
| جلسات المتصفح لكل محادثة | `modules/core/agents/luna_browser_sessions.py` + ربط `modules/services/agent_tools.py:126-175` — **PR #202 مدمج 2026-12-13** | مُختبر على Linux (11 اختبارًا معزولًا) | تنفيذ [runbook القبول](BROWSER_SESSION_LIFECYCLE_WINDOWS_ACCEPTANCE_AR.md) على Windows |
| Windows Sandbox | `modules/core/agents/luna_windows_sandbox.py` (478 سطرًا؛ تجهيز snapshot + `.wsb` فقط، لا تشغيل ولا إنفاذ) | تجهيزي | إنفاذ عزل قابل للقياس واختبارات اختراق — المرحلة 5 |
| Subagents | `modules/core/agents/luna_subagents.py` + `luna_agent_teams.py` (Provider registry لكل دور فوق `ModelRouter` بـpurpose مخصص + TaskBoard باعتماديات DAG + رسائل بين الوكلاء + fork من تاريخ محادثة مهذب + إيقاف/اكتشاف + مراجعة verifier إجبارية قبل إعلان الإنجاز) + `loky_parallel_agents.py` | مُختبر على Linux (10 اختبارات: `tests/test_luna_agent_teams.py`) | تشغيل فعلي على Windows بوكيلين على مزودين حقيقيين مختلفين — شرط خروج المرحلة 4 |
| تفكيك `main.py` | `main.py` (7140 سطرًا؛ قيد التفكيك عبر نمط State Owner — PRs #200/#201) | جارٍ | استكمال نقل الملكية — المرحلة 2 |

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

## المرحلة 6 — التجربة: الأفاتار والشخصية والاستباق

**النطاق:** إكمال مسار الأفاتار وفق [خارطة الأفاتار](LUNA_AVATAR_MASTER_ROADMAP_AR.md) و[Issue #112](https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/issues/112) (المرحلة A مدمجة — PR #206) · Personality Engine (شخصية مستقلة عن الموديل) · Predictive Core (تنبيه استباقي فوق ProactiveEngine القائم).

**قاعدة:** هذه الطبقة فوق أنظمة المراحل 1–5؛ لا تُبدأ قبل استقرار أساسها.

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
