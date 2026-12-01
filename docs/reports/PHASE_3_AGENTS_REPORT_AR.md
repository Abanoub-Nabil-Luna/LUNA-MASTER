# تقرير المرحلة 3 — محرك الوكلاء والاستقلالية (2026-11)

> الفرع: `vibe/phase3-agents-1edab4` (مكدس فوق `vibe/phase2-mind-1edab4` — PR #18)

## الهدف
تحويل محرك الوكلاء من بنية موجودة غير موصولة إلى منظومة تشغيلية فعلية:
إلغاء مهام، طابور بأولويات، استرداد بعد الأعطال، تقارير تقدم حقيقية،
مستويات استقلالية، ذاكرة دلالية موصولة، ومجلس مراجعة متعدد الوكلاء.

## ما تم تنفيذه (بالأدلة)

### 1. توسيع TaskOrchestrator — `modules/core/loky_foundation.py`
| الوظيفة | الحالة | الدليل |
|---|---|---|
| `cancel_task(task_id, reason)` | `verified_complete` | إلغاء المهمة + كل الخطوات غير المنتهية، مسح توكن الموافقة، حدث `task.cancelled`، تدقيق. اختبار `test_cancel_task_*` |
| `priority` في `create_task` + `queued_tasks()` | `verified_complete` | أولوية ‎-100..100 مع رفض القيم غير الرقمية، ترتيب الطابور بالأولوية ثم الأقدم. اختبار `test_priority_and_queued_tasks_ordering` |
| `recover_stale_tasks()` | `verified_complete` | الخطوات/المهام `running` تعود `pending` بعد أعطال مع علامة `recovered`. اختبار `test_recover_stale_tasks_after_crash` |
| `task_progress(task_id)` | `verified_complete` | تقرير مبني على حالات الخطوات المخزّنة (لا تقديرات): نسبة مئوية + عدّادات. اختبار `test_task_progress_*` |
| `AutonomyPolicy` | `verified_complete` | 4 مستويات: `read_only` / `plan_only` / `approval_required` (الافتراضي — يحافظ على السلوك الحالي) / `auto_low_risk` (تنفيذ دفعي للخطوات منخفضة المخاطر فقط عبر `run_auto_steps`). الخطوات medium فأعلى تبقى خلف بوابة الموافقات دائمًا. اختبارات `test_autonomy_*` و`test_execute_step_blocked_*` و`test_run_auto_steps_*` |

### 2. الذاكرة الدلالية الموصولة — الجزء المتبقي من المرحلة 2
- `SemanticMemory.observe()` جديدة في `modules/core/loky_memory_plus.py`: تلتقط الحقائق الشخصية (اسم/شغل/مدينة/دراسة/عمر) وأوامر الحفظ الصريحة («احفظ/افتكر») فقط — ليست كل رسالة شات. الأسرار تُرفض داخليًا في `add`.
- الربط في `main.py`: `MEMORY_PLUS = SemanticMemory(BASE_DIR)` بعد `FOUNDATION`، وسياق `context_block` يُضاف لسياق `HUB.context_for` في `send_message`، والملاحظة تعمل فقط خارج وضع الخصوصية، مع حماية استثناءات وتدقيق `memory_plus_init_failed`.
- الحالة: `implemented_needs_device_test` (يحتاج تشغيلًا فعليًا على Windows للتأكد من سلوك التخزين مع بيانات حقيقية).

### 3. مجلس المراجعة متعدد الوكلاء — `loky_agents.Orchestrator` أصبح موصولًا
- `AGENT_ORCHESTRATOR = Orchestrator(_thinking_llm)` في `main.py` (نفس مهايئ LLM محرك التفكير).
- `CouncilWorker(QThread)`: أكثر من وكيل متخصص يجيب → `numeric_conflicts` يكشف التعارضات رقميًا محليًا → إجابة موحّدة. استشاري فقط: لا ينفّذ أدوات ولا يلمس الملفات.
- مسار التشغيل في `send_message`: يُستخدم المجلس فقط عندما يكون الطلب **معقدًا** (تصنيف `classify_request`) ويحتوي أفعال تحليل (حلّل/قارن/رأي/خطة…)؛ أي طلب تنفيذي يبقى على مسار `ToolAgent` القائم ببوابة الموافقات. فشل/انشغال المجلس يرجع للوكيل التنفيذي تلقائيًا.
- الحالة: `implemented_needs_device_test` (يحتاج مفتاح مزود فعليًا للاختبار الحقيقي).

### 4. إعداد المستوى
- `FOUNDATION.orchestrator.autonomy = AutonomyPolicy(PARTIAL_FEATURES.state.get('autonomy_level', 'approval_required'))` — القيمة الافتراضية تحافظ على السلوك الحالي تمامًا.

## الاختبارات
- `tests/test_phase3_agents.py`: **13 اختبارًا** جديدة (إلغاء، أولويات، استرداد، تقدم، استقلالية، ملاحظة الذاكرة، تشكيل المجلس، حارس ربط main.py).
- المجموعة الكاملة: **683 ناجحًا، 0 فاشل** (`python3 -m pytest -q`).
- CI: يُشغَّل على الـPR (Windows validation and build).

## المخاطر
- المجلس يستهلك استدعاءات نموذج أكثر (2-3 وكلاء) — مقيّد بالطلبات المعقدة التحليلية فقط.
- ملاحظة الذاكرة تضيف كتابة للقرص مع كل حقيقة شخصية — الكتابة ذرية ومحدودة بـ600 حرف مع دمج التكرار.

## ما لم يُختبر بعد
- تشغيل الواجهة الفعلية على Windows (المجلس، مسار الذاكرة) — `implemented_needs_device_test`.
- استدعاء council بنموذج حقيقي (يتطلب مفتاح Groq/Gemini).

## البقاء للمراحل القادمة
- Phase 4: الواجهة (Design System/Frost UI موجود جزئيًا من PR #15).
- تسجيل الحالة في لوحة التطوير (`docs/team/DEV_BOARD_AR.md` في PR #17) بعد الدمج.
