# تقرير دفعة مواءمة الصلاحيات — 13 ديسمبر 2026

**الفرع:** `vibe/permission-alignment-batch2-9af691` — **الهدف:** إصلاح فجوتين حقيقيتين اكتشفهما تدقيق صدق مسار الصلاحيات (منح الوكيل → بوابة التنفيذ)، بالكود الفعلي لا بالوصف.

## المنهج

قراءة الكود الفعلي للسلسلة كاملة: `ToolAgentWorker` في `modules/workers/background.py` (يمرر `grant_permission=_grant_agent_permission`) → `ToolAgent._permission` في `modules/core/agents/loky_agent_loop.py` (يمنح `central_permission_description(tool.name, tool.description, args)`) → `main.py::_grant_agent_permission` → `ApprovalManager.consume` في `modules/foundation/permissions.py` (تطابق حرفي للموافقات المربوطة) → بوابات التنفيذ في `modules/services/agent_tools.py` و`modules/core/agents/loky_windows_native.py` و`modules/integration/gates.py`.

## الفجوة 1 — أدوات app_control مرفوضة دائمًا من مسار الوكيل (مُصلحة)

| البيان | التفصيل |
|---|---|
| الملف | `main.py` — `_grant_agent_permission` |
| المشكلة | مجموعة الصلاحيات المسموح منحها كانت تستثني `app_control`، فيرجع `False` دائمًا لأي أداة تعلن `permission='app_control'` حتى بعد موافقة المستخدم على نافذة التأكيد |
| الأدوات المتأثرة | `browser_task`، `start_luna_voice_service`، `stop_luna_voice_service`، `windows_sandbox_launch`، `luna_virtual_prop` |
| الإصلاح | إضافة `app_control` إلى المجموعة مع تعليق يوثق الضوابط: تأكيد حي قبل المنح، موافقة `once` مربوطة ببصمة المدخلات، TTL دقيقتين، وبوابة التنفيذ تعيد الفحص عند نقطة التأثير |
| الأمان | لم يتغير: لا منح بلا قرار مستخدم مباشر، ولا تجاوز لبوابات التنفيذ (fail-closed) |

## الفجوة 2 — اختلاف وصف المنح عن وصف بوابة التنفيذ (مُصلحة)

| البيان | التفصيل |
|---|---|
| الملف | `modules/services/agent_tools.py` |
| المشكلة | `browser_task` وخدمتا الصوت كانتا تستخدمان نصًا عربيًا مختلفًا في `_require_agent_tool_permission` عن وصف `Tool(...)` الممنوح عند القبول؛ ولأن `consume` يطابق الموافقات المربوطة حرفيًا، كانت الموافقة تُرفض عند التنفيذ رغم منحها |
| الإصلاح | ثوابت وصف واحد (`_BROWSER_TASK_DESCRIPTION`، `_VOICE_SERVICE_START_DESCRIPTION`، `_VOICE_SERVICE_STOP_DESCRIPTION`) مستخدمة في المنح وفي `Tool(...)` وفي بوابة التنفيذ |
| ملاحظة | `windows_sandbox_launch` و`luna_virtual_prop` كانا يستخدمان الثوابت نفسها أصلًا — لم يُلمسا |

## الفجوة 3 — صف WASM قديم في سجل القدرات (مُصلحة)

| البيان | التفصيل |
|---|---|
| الملف | `modules/core/core_foundation/luna_capability_runtime.py` — صف `wasm_plugin_runtime` |
| المشكلة | النص يقول «الموافقات المركزية وواجهة التشغيل لم تُوصلا بعد» بينما `_confirm_plugin_execution` في `modules/ui/integrations_center.py` يمنح `plugin_execute` مركزيًا بموافقة مربوطة ببصمتي الكود والمدخلات، والصفحة مدمجة في الإعدادات عبر `open_extensions_dialog(..., WASM_PLUGIN_RUNTIME, _confirm_plugin_execution)` في `main.py` |
| الإصلاح | النص الآن يوثق مسار الموافقة الفعلي بدل نفيه |

## الاختبارات

`tests/test_permission_alignment_batch2.py` — 7 اختبارات:

1. عقد المصدر: مجموعة منح `app_control` موجودة في `main.py`.
2. عقد المصدر: أدوات `app_control` الخمس معلنة مع تأكيد.
3. عقد المصدر: تطابق ثوابت الوصف بين المنح و`Tool(...)` والبوابة.
4. عقد المصدر: صف WASM بلا عبارة القِدم ومع النص الصحيح.
5. سلوك: موافقة `app_control` مربوطة بوصف مطابق تُقبل في `ExecutionGate.require`.
6. سلوك: نفس الموافقة بوصف مختلف تُرفض بـ`PermissionDenied`.
7. سلوك: موافقة جلسة من بوابة واجهة (مثل `window_automation`) تُجيز بوابة التنفيذ بأي وصف (مسار أدوات `screen_*`).

**حالة التشغيل:** لم تُشغَّل. بيئة التنفيذ هنا لا تحتوي مفسر Python؛ الاختبارات مكتوبة وفق أنماط `tests/test_windows_uia_control_batch.py` وتُشغَّل محليًا بـ`pytest tests/test_permission_alignment_batch2.py` أو عبر CI عند توفر الـRunner.

## ما لم يُفعل في هذه الدفعة

- فحص بقية صفوف `snapshot()` مقابل الكود صفًا صفًا (فُحص صفّا UIA وWASM فقط).
- تشغيل الاختبارات فعليًا وبناء Windows — يتطلب جهازًا ببيئة المشروع.
- حل حجب GitHub Actions بسبب الفوترة — قرار مالك المستودع.
