# LUNA MODULE CONTRACTS — عقود الوحدات

> التاريخ: 2026-12-04 · المصدر: `modules/foundation/contracts.py` + `registry.py` + `examples.py`
> الحالة: **منفّذ ومُختبَر** (20 اختبارًا عقود في `tests/test_foundation_contracts.py`).

## 1. ModuleManifest — العقد الوحيد لتسجيل أي وحدة

```python
from contracts import ModuleManifest, IMPLEMENTED, require_valid_manifest

manifest = ModuleManifest(
    id="echo_provider",                 # إلزامي: kebab/snake، بلا مسافات
    name="Echo Provider",
    version="1.0.0",
    interface_role="ai_provider",        # من INTERFACE_ROLES (10 أدوار)
    implementation_status=IMPLEMENTED,  # IMPLEMENTED | SAMPLE | CONTRACT_ONLY | NOT_IMPLEMENTED
    dependencies=["events_bus"],        # معرّفات وحدات أخرى
    python_dependencies=[],             # إلزامية فارغة لو CONTRACT_ONLY
    config_schema={},
    permissions=[],                     # من PERMISSION_LEVELS (8 مستويات)
    events_emitted=["conversation.updated"],
    events_subscribed=[],
    entry_point="examples:EchoProvider",
    description="...",
    known_limitations=["نموذج تعليمي بلا استدعاء شبكة"],
    test_evidence="tests/test_foundation_contracts.py::test_...",  # إلزامي لو IMPLEMENTED
)
require_valid_manifest(manifest)  # يرفع ManifestError عند المخالفة
```

قواعد التحقق المُنفَّذة فعليًا (`validate_manifest`):
- `id` صالح وغير فارغ وبلا مسافات.
- `interface_role` ضمن `INTERFACE_ROLES` (ai_provider, voice_engine, memory_engine, browser_automation,
  computer_control, research_engine, task_agent, workspace_connector, ui_panel, utility).
- `implementation_status` ضمن الحالات الأربع.
- `IMPLEMENTED` **يتطلب** `test_evidence` — لا دليل اختبار = manifest مرفوض.
- `CONTRACT_ONLY` لا يعلن `python_dependencies`.

## 2. التمييز الإلزامي بين الحالات

| الحالة | المعنى | مثال في المستودع |
|---|---|---|
| `IMPLEMENTED` | كود يعمل مع دليل اختبار فعلي | — (لا شيء من الوحدات القديمة حُدّثت لهذه الحالة بعد) |
| `SAMPLE` | تنفيذ تعليمي مكتمل منطقيًا بلا ادعاء إنتاجية | `EchoProvider`, `ShortTermMemory` |
| `CONTRACT_ONLY` | واجهة تُعرّف الشكل فقط، كل الطرق ترفع `NotImplementedError` | `BrowserAutomationContract` |
| `NOT_IMPLEMENTED` | مُخطَّط فقط | — |

**ممنوع منعًا باتًّا** تسليم واجهة بحالة تُوحي بأنها محرك عامل.

## 3. ServiceRegistry — آلية التسجيل القياسية

```python
from registry import ServiceRegistry, UNKNOWN, HEALTHY, DEGRADED, FAILED

reg = ServiceRegistry()
reg.register(manifest, factory=lambda: EchoProvider())  # factory اختيارية
reg.get("echo_provider")        # تهيئة كسولية بعد حل الاعتماديات
reg.initialize_all()            # فشل وحدة = عزل (FAILED) بلا إسقاط الباقي
reg.health("echo_provider")     # UNKNOWN/HEALTHY/DEGRADED/FAILED
reg.by_role("ai_provider")      # اكتشاف بالدور
reg.stop_all()                  # إيقاف بترتيب عكسي (close/stop)
```

- حل الاعتماديات **طوبولوجي**: دورة اعتماديات أو اعتمادية مفقودة تُرفع صراحة.
- وحدة `CONTRACT_ONLY` بلا factory تُسجَّل بحالة `DEGRADED` — حاضرة للاكتشاف، غير قابلة للتشغيل.
- كل العمليات thread-safe.

## 4. شكل استجابة المزوّد الموحد (منفّذ كنموذج في `examples.py`)

```python
{
  "text": str,                    # النص الكامل (غير streaming)
  "provider": str,                # اسم المزوّد
  "model": str,                   # اسم النموذج
  "usage": {"prompt_tokens": int, "completion_tokens": int} | None,
  "capabilities": {...},          # ما يدعمه المزوّد فعليًا
}
```

`EchoProvider.respond(messages) -> dict` هو المرجع لكل مهايئ مزوّد قادم في الطبقة B.

## 5. الأمثلة المرجعية الثلاثة (`modules/foundation/examples.py`)

| المثال | الحالة | الدور المستقبلي |
|---|---|---|
| `EchoProvider` | SAMPLE | مرجع مهايئ AI (طبقة B) |
| `ShortTermMemory` | SAMPLE | مرجع محرك ذاكرة بحد FIFO (طبقة D) |
| `BrowserAutomationContract` | CONTRACT_ONLY | عقد أتمتة متصفح (طبقة F) — كل طرقه ترفع `NotImplementedError` |
