# LUNA TARGET ARCHITECTURE — العمارة المستهدفة

> التاريخ: 2026-12-04 · المرجع: LUNA_FOUNDATION_AUDIT.md (عيوب D1–D10)
> المنهجية: حدود واضحة بين الأنظمة، وحدات معتدلة (لا microservices)، بلا إعادة كتابة للتطبيق الحالي.

## 1. المبدأ الحاكم

LUNA اليوم مونوليث `main.py` (7388 سطرًا، D1). العمارة المستهدفة **لا تحذف المونوليث دفعة واحدة**،
بل تُدخل حدودًا تدريجيًا: كل قدرة جديدة تُبنى كوحدة بعقد واضح (انظر LUNA_MODULE_CONTRACTS.md)،
وكل لمسة على ميزة قائمة هي فرصة لسحبها خلف حد. المونوليث يظل طبقة عرض وربط (composition root) حتى اكتمال الترحيل.

## 2. الحدود المعمارية (A–H)

| الحد | المحتوى | الموقع الحالي | الهدف |
|---|---|---|---|
| **A. Application Core** | دورة حياة، تكوين، سجل خدمات، أحداث، تنفيذ خلفي، إدارة أخطاء | منتشرة في main.py | `modules/foundation/` (registry/events/config) + نواة مستقبلية |
| **B. AI Intelligence** | مهايئات مزوّدين، سجل نماذج، اكتشاف قدرات، توجيه، fallback، streaming، tool calls | `lok_model_router.py` + `loky_hybrid_runtime.py` | طبقة B فوق عقود `foundation` |
| **C. Agent Orchestration** | مخطط مهام، سجل وكلاء/أدوات، تنفيذ، موافقات، إلغاء، تحقق | `loky_agent_loop.py`، `loky_agents.py` | فوق دورة حياة المهام الموحدة (`foundation/tasks.py`) |
| **D. Memory & Knowledge** | سياق قصير، ذاكرة طويلة، تفضيلات، سجل محادثات، استرجاع دلالي | `loky_dialog_memory`، `loky_daily_memory`، `loky_memory_plus`، `loky_embeddings` | توحيد الحدود ثم واجهة استرجاع موحدة |
| **E. Multimodal** | ASR/TTS، wake-word، جلسات صوت، فهم صور/شاشة/مستندات/فيديو | `loky_speech`، `lok_wake_word`، `lok_visual_avatar` | عقود voice_engine/vision معطاة في LUNA_MODULE_CONTRACTS.md |
| **F. Computer Interaction** | UI Automation، ماوس/كيبورد، نوافذ، متصفح، لقطات، ملفات + تحقق صلاحيات | `computer_control.py`، `loky_computer_agent.py`، `loky_pc_remote` | **إلزامي**: كل شيء يمر عبر `foundation/permissions.py` |
| **G. Workspace** | مشاريع، ملاحظات، مهام، تذكيرات، inbox، مستندات، connectors | `modules/study`، `modules/learning` | عقود workspace_connector |
| **H. Presentation** | النافذة الرئيسية، لوحة أوامر، tray، واجهات محادثة/صوت/مهام، design system | `main.py`، `lok_ui_kit.py`، `luna_design/`، `modules/ui/command_palette.py` | إبقاء luna_design كمصدر وحيد للـtokens |

## 3. قواعد الاتجاه (Dependency Rules)

1. `H (Presentation) → A → (B, C, D, E, F, G)` — لا شيء عكس ذلك.
2. الحزم B–G **لا تستورد بعضها بشكل مباشر** — التواصل عبر `foundation/events.py` أو عقد صريح.
3. `modules/foundation/` **stdlib فقط، بلا Qt** — قابلة للاختبار headless (مثبتة: 64 اختبارًا).
4. `luna_design/` لا تستورد من modules — اتجاه واحد فقط.
5. ممنوع `global` جديد في main.py؛ الحالة المشتركة تنتقل إلى سجل الخدمات تدريجيًا (D1).

## 4. خريطة الاعتماديات

```
                    ┌───────────────────────────┐
                    │   H  Presentation (main)  │
                    └─────────────┬─────────────┘
                                  │
                    ┌─────────────▼─────────────┐
                    │  A  Application Core      │
                    │  foundation/registry      │
                    │  foundation/events        │
                    │  foundation/config        │
                    └──┬──────┬──────┬──────┬───┘
             B AI      │      │      │      │   E Multimodal
             C Agents  │      │      │      │   F Computer
             D Memory  │      │      │      │   G Workspace
```

كل وحدة B–G تُسجَّل عبر `foundation/registry.py` بـ`ModuleManifest`، وتتبادل عبر `EventBus`.

## 5. نقاط تكامل العرض (Presentation Integration Points)

| النقطة | الحالي | التكامل المستقبلي |
|---|---|---|
| صفحات main.py | `pages.setCurrentWidget(...)` | أوامر لوحة الأوامر (command_palette) تتصل بنفس الآلية — منفّذ |
| تحديث المزوّد | `sync_overview_panel()` مباشرة | استبدال تدريجي بحدث `module.health_changed` / `message.completed` |
| إرسال رسالة | `send_message()` متزامن | خيط خلفي + `message.delta` عبر EventBus + جسر Qt signal |
| موافقات | لا يوجد UI | حوار موافقة يستهلك `task.needs_approval` ويستدعي `PermissionManager` |
| المهام | لا يوجد Task Dock | عرض حالة `Task` من دورة الحياة الموحدة |

> **تنبيه صرامة**: كل ما في القسم 5 من علامة "التكامل المستقبلي" هو **تصميم فقط** — غير منفّذ.
> المنفّذ فعليًا: لوحة الأوامر، ونظام التصميم luna_design، وحزمة foundation كعقود مُختبَرة.
