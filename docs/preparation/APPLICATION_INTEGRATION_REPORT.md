# APPLICATION_INTEGRATION_REPORT — تقرير دمج الأساس في التطبيق الحقيقي

> الحالة: IMPLEMENTED (الطبقة) / INTEGRATION TESTED (السلوك) / BLOCKED جزئيًا (تشغيل Windows فعلي)
> الفرع: `vibe/prep-veio-1edab4`

## 1. ما دُمج فعلًا

### طبقة التكامل `modules/integration/` (composition root صغير)
- `AppFoundation` — يملك `ServiceRegistry + EventBus + PermissionManager + StructuredLogger`؛ تهيئة وإيقاف صريحان (`initialize()/shutdown()` تُعيد أخطاء التنظيف المراقَبة).
- `ExecutionGate` — نقطة قرار واحدة fail-closed (صلاحية غير معروفة/استثناء/طوارئ = رفض).
- `QtEventBridge` — جسر Qt: يشترك في `'*'` ويحوّل كل حدث إلى `Signal(object)`؛ تحديثات الواجهة عبر signals فقط (queued تلقائيًا بين الخيوط).
- `RouterAdapter` / `ContextMemoryAdapter` — مهايئات رقيقة **صادقة** (انظر §2).

### التسجيل في main.py (حقن جراحي — لا إعادة كتابة)
1. بعد إنشاء `MODEL_ROUTER` مباشرة: `FOUNDATION.initialize(model_router=MODEL_ROUTER, context_memory_fn=build_model_context)` — **الموجّه الحقيقي نفس الكائن**، لا موجّه ثانٍ ولا تغيير مزوّد/fallback.
2. `EXECUTION_GATE = ExecutionGate(FOUNDATION.permissions, audit=...)` + `luna_gate.configure(...)` + مزامنة `set_emergency_stop(bool(LOK.emergency_stopped))` داخل `toggle_emergency_stop`.
3. `send_message`: التقاط `sid = active_session().get('id')` و`msg_id` **قبل** `worker.start()` في `_ORIGIN_CHAT_REQUEST` — عامل محادثة واحد في كل مرة مضمون بالتصميم القائم (`new_chat`/`set_busy` يمنعان التداخل)، فلا يمكن التصاق رد متأخر بجلسة خاطئة.
4. `on_ai_reply`: نشر `message.completed` + `memory.updated` (عند تغيّر الحقائق فقط). `on_ai_error`: نشر `message.failed` — كلها بعزل try/except كامل: فشل النشر لا يمس مسار الرد/الخطأ أبدًا.
5. بعد `QApplication`: `QtEventBridge(FOUNDATION.bus)` موصول بمستقبِل تشخيصي صادق (حد 50 حدثًا في الذاكرة — لا واجهة مزيفة، لا تخزين دائم).

## 2. الصدق حول الذاكرة والـstreaming (إلزامي)

- `ContextMemoryAdapter` = **استرجاع سياق المحادثة فقط** (`build_model_context` الحقيقي). ليس ذاكرة طويلة الأمد، ليس تخزينًا، لا يكتب ملفات — أثُبت باختبار `test_context_memory_adapter_writes_no_files`.
- JSON قائم (محادثات/ذاكرة) **لم يُلمس** — لا ترحيل SQLite في هذه المهمة (أساس ترحيل فقط).
- **لا `message.delta` مزيف**: مسار النموذج الحالي completion واحد؛ streaming غير منفذ وموثّق كغير منفذ في `LUNA_EVENT_SCHEMA` و`bridge.py`. حماية مصدر تمنع نشره: `test_no_fake_streaming_delta`.
- `message.failed` أُضيف إلى `EVENT_SCHEMAS` (`{'conversation_id', 'message_id', 'error'}`).

## 3. الأدلة

- الاختبارات: `tests/test_integration_bootstrap.py` — 40 اختبارًا (34 ناجح محليًا + 1 متخطى بلا Qt النظام محليًا + حمايات مصدر). المجموعة الكاملة: **1037 ناجح / 0 فاشل** (`PYTHONPATH=".:modules/core:modules/study:modules/learning:modules/ui:modules/company" python3 -m pytest tests/ -q -p no:cacheprovider`).
- حمايات مصدر main.py: التسجيل بلا نسخة ثانية، التقاط الجلسة قبل بدء العامل، الجسر بعد QApplication، مزامنة الطوارئ — كلها محمية باختبارات مصدر.
- سلوك AIWorker القائم لم يُستبدل ولا يُكرَّر: نفس `AIWorker(QThread)`، نفس `answer_ready/error_ready`، نفس دورة الحياة.

## 4. BLOCKED / متبقٍ

- تشغيل التطبيق الفعلي على Windows والتحقق البصري: **BLOCKED** محليًا (بيئة Linux headless بلا libglib حتى لـQCoreApplication) — يُغطى بسير CI الجديد على الفرع.
- اختبار الجسر عبر Qt signal يعمل على Windows/CI فقط (`importorskip` موثق).

---

# إضافة مهمة الإصلاح بعد الدمج — VEIO Post-Merge Critical Repair

> الفرع: `fix/veio-post-merge-critical-audit-20261204` (أساسه `main` = `e7d470f` بعد دمج PR #49)
> الحالة: IMPLEMENTED + UNIT TESTED (محليًا) / BLOCKED (بدء Windows الفعلي حتى تشغيل CI جديد)

## عيب الملكية المؤكد وإصلاحه

بعد دمج PR #49، كان `main.py` يستبدل الأساس القديم بالسطر `FOUNDATION = AppFoundation()` — فيفقد التطبيق
`system_guidance/catalog_report/status_report/memory.add/memory.search` عند بناء system prompt البدئي، وهو التفسير
المصدري الأقوى لاستثناء بدء Windows في run #136/#137 (`Unhandled exception in script`).

**نموذج الملكية المُصلح (fail-safe):**
- `FOUNDATION` = `LOKYFoundation` القديم — يبقى كما هو، وتستخدمه المجموعات والـHub و`build_system_prompt`.
- `APP_FOUNDATION` = `AppFoundation` الجديد (طبقة التكامل فقط: registry/events/permissions/logging).
- `_EXECUTION_GATE = ExecutionGate(APP_FOUNDATION.permissions, ...)` + `luna_gate.configure(...)`.
- `QtEventBridge` وكل أحداث التكامل عبر `APP_FOUNDATION.bus` — وليس القديم.
- `FOUNDATION.memory.hybrid` يبقى على الأساس القديم (سلوك قائم).
- فشل `APP_FOUNDATION.initialize()` → `APP_FOUNDATION = None` فقط (القديم سليم)؛ البوابة بلا تصريح = رفض fail-closed لأفعال أصل-الوكيل؛ تشخيصات التكامل لا تُسقط تهيئة غير ذي صلة.

## إضافات أخرى في main.py
- **excepthook مبكر** أعلى الملف: يكتب نوع/رسالة/traceback (مع redact للأسرار sk-/gsk_/Bearer/api_key) إلى
  `logs/startup_diagnostics.log` قبل dialog PyInstaller — أدلة بدء حقيقية بدل عنوان نافذة فقط.
- **علامة صحة بدء حقيقية**: `LOK.audit('application_startup_complete', ...)` بعد `application_start` وقبل `app.exec()`.
- **تنظيف دورة الحياة**: `_shutdown_integration_layer` (مرة واحدة) على `app.aboutToQuit` — `bridge.shutdown()` +
  `APP_FOUNDATION.shutdown()` (أخطاء audit مراقَبة) + `luna_gate.configure(None)`. لا تنظيف قديم أُزيل.

## ربط بوابات الواجهة بالمدير المركزي
- `modules/integration/permissions_bridge.py` جديد: `LEGACY_GATE_TO_CENTRAL` (10 معرفات → صلاحيات مركزية)،
  `sync_legacy_gate` (grant/revoke فوري، بلا كتم)، `make_central_sync_callback`.
- `PartialFeatureSuite.set_central_permission_sync(...)`: كل منح/إبطال من واجهة المستخدم يتزامن لحظيًا مع `PermissionManager`.
- `PermissionManager.revoke_permission(permission, reason)` أُضيف (كان مفقودًا رغم استدعاء الجسر له).

## الأدلة
- `tests/test_post_merge_repair.py` (جديد، 24 اختبارًا): هوية الأساسين منفصلة (كائنات حقيقية في tmp_path)،
  system_guidance/catalog/status/memory/hybrid تعمل على القديم، فشل التهيئة لا يُبطل القديم، الجسر (grant→مرور /
  revoke→DENIED / callback None→skip)، مصفوفة fail-closed لـPcRemote (بلا بوابة/منتهية/مبطلة/once/طوارئ/توكن-بلا-بوابة)،
  دورة حياة الجسر.
- `tests/test_integration_bootstrap.py`: 4 اختبارات مستبدلة (ownership سطري لا سلسلة-فرعية، fail-closed بلا بوابة،
  توكن-بلا-بوابة = DENIED، الجسر بعد QApplication عبر APP_FOUNDATION).
- المجموعة الكاملة: **1063 ناجح / 0 فاشل / 3 متخطاة** (خط الأساس 1039 في run #137).
- py_compile + ast.parse لكل ملف معدّل. بدء Windows الفعلي: BLOCKED حتى تشغيل CI جديد على هذا الفرع.
