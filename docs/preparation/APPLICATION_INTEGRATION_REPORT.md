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
