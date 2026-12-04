# LUNA EVENT SCHEMA — مخطط الأحداث الموحد

> التاريخ: 2026-12-04 · المصدر: `modules/foundation/events.py`
> الحالة: **منفّذ ومُختبَر** (24 اختبارًا في `tests/test_foundation_events_tasks.py`).

## 1. الأحداث القياسية (18 حدثًا)

كل حدث له مخطط حقول إلزامية مُنفَّذ في `EVENT_SCHEMAS` — النشر بحقول ناقصة **يرفض** فورًا.

| الحدث | الحقول الإلزامية | الطبقة المصدر |
|---|---|---|
| `conversation.started` | conversation_id | B |
| `conversation.updated` | conversation_id | B |
| `message.delta` | conversation_id, message_id, delta | B (streaming) |
| `message.completed` | conversation_id, message_id | B |
| `voice.started` | session_id | E |
| `voice.transcribed` | session_id, text | E |
| `voice.interrupted` | session_id | E |
| `screen.context.updated` | window_title | F |
| `task.created` | task_id, goal | C |
| `task.progress` | task_id, progress | C |
| `task.needs_approval` | task_id, permission | C |
| `task.completed` | task_id | C |
| `task.failed` | task_id, error | C |
| `task.cancelled` | task_id | C |
| `memory.created` | memory_id | D |
| `memory.updated` | memory_id | D |
| `memory.deleted` | memory_id | D |
| `module.health_changed` | module_id, health | A |

## 2. EventBus — الاستخدام

```python
from events import Event, EventBus

bus = EventBus()
unsub = bus.subscribe("message.delta", handler)   # أو "*" لكل الأحداث
bus.publish(Event(name="message.delta",
                  payload={"conversation_id": "c1", "message_id": "m1", "delta": "مرحبا"},
                  source="ai_layer"))
unsub()  # إلغاء الاشتراك
```

الضمانات المُنفَّذة:
- **رفض الأسماء غير المعروفة** — لا حدث خارج المخطط.
- **رفض الحقول الناقصة** — schema إلزامية.
- **عزل المشتركين**: فشل مشترك لا يمنع البقية ولا يكسر النشر.
- **استدعاء المشتركين خارج القفل** — لا deadlock.
- `history` محدود بـ200 حدث (backpressure بسيط).
- Thread-safe (مُختبَر: 4 خيوط × 50 حدثًا).

## 3. جسر Qt المستقبلي (تصميم فقط — غير منفّذ)

الواجهة الحالية تعمل عبر استدعاءات مباشرة. عند ربط الطبقات B/C بالواجهة:
1. خيط خلفي ينشر `message.delta` على EventBus.
2. جسر (QObject) يشترك في `*` ويحوّل الحدث إلى Qt signal عبر queued connection.
3. الواجهة تُحدَّث في الخيط الرئيسي — **UI لا يتجمد أبدًا**.

> هذا الجسر **غير مكتوب بعد** — وجود EventBus عقد جاهز فقط.
