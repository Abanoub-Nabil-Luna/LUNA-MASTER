# تقرير Proactive Core — الدفعة 1: أساس الاستباقية والتكاملات الموحدة

**الفرع:** `vibe/proactive-core-batch1` (منشأ من `origin/main` @ `d2af9ae`)
**التاريخ:** 2026-12-14
**المصدر:** تقرير البحث العميق `VEIO_Deep_Research_Proactivity_Integrations_2026-12-12_AR.md` (المرفوع من المالك)
**النطاق:** بنود P0 من ترتيب التنفيذ المقترح في التقرير (§13): Background Host، طبقة الأحداث، القاضي الاستباقي، مركز التكاملات الموحد، Durable Task Runner، صندوق الموافقات.

---

## 1. قرارات معمارية من الدراسة (قبل كتابة أي كود)

درسنا الكود الفعلي مقابل ادعاءات التقرير، فوجدنا بنية أساسية جيدة موجودة **أصلًا** — لذلك التزمت القاعدة: **بناء فوقها لا موازاتها**:

| التقرير قال «لم أجد» | ما وجدناه فعليًا في الكود | القرار |
|---|---|---|
| «لا يوجد Event bus عام موحد» | `modules/foundation/events.py`: EventBus صارم بمخططات مدققة | **توسيع** `EVENT_SCHEMAS` بأسماء جديدة لا إنشاء ناقل مواز |
| «لا يوجد Durable Runner» | `modules/foundation/tasks.py`: عقود حالة + جدول انتقالات Orchestrator | **الاشتقاق من المفردات المركزية** (`legal_orchestrator_transition`) لا قاموس حالة جديد |
| «لا إدارة OAuth/Connections موحدة» | `luna_integrations.IntegrationHub` بعملاء GitHub/MCP/A2A + `foundation.permissions` بوابة مركزية | **طبقة `ConnectorProvider` فوق الموجود** + بوابة محقونة إلزامية |
| «لا يوجد قاضي استباقي» | `learning/proactive_engine.py` تذكيرات زمنية فقط (Qt) | وحدة قرار **جديدة بلا Qt** لا تلمس ProactiveEngine إطلاقًا |
| «لا صندوق موافقات موحد» | `ApprovalManager/PermissionManager` بموافقات once + bind_description | الصندوق **يمنح داخل PermissionManager نفسه** — لا مخزن صلاحيات ثانٍ |

## 2. الوحدات الجديدة (7 ملفات + توسيع واحد)

### 2.1 `modules/foundation/events.py` (توسيع)
6 أسماء أحداث جديدة في `EVENT_SCHEMAS`: `integration.event_received`, `proactive.decision`, `proactive.brief_ready`, `approval.requested`, `approval.resolved`, `durable.task_updated`. لم يُمس أي سلوك قائم.

### 2.2 `modules/integration/veio_event_intake.py` (جديد)
- `normalize_external_event()`: تطبيع مصدر/نوع/حمولة → مفتاح `event_key` حتمي (`source:kind:external_id` أو بصمة SHA-256 من الحمولة).
- تنظيف أسرار إلزامي من الحمولة (`foundation.secrets.scrub_text`) وقصّ إلى 8000 حرف قبل أي تخزين.
- `EventIntake.submit()`: رفض المكرر (fail-closed مع persist اختياري للمفاتيح)، نشر عبر EventBus فقط — **لا يستدعي أي نظام تنفيذ مباشرة**.

### 2.3 `modules/core/veio_proactive_v2.py` (جديد)
- `QuietHours` (نوافذ ليلية تعبر منتصف الليل)، `NotificationBudget` (حد نافذة متزحلقة)، `ProactivePolicy` (قوائم مصادر مسموحة + مستويات استقلالية `notify_only/suggest/act_with_approval` لكل فئة).
- `ProactiveJudge.evaluate()`: قرار حتمي مُسبَّب من `{ignore, digest, notify, suggest, task}` مع أسباب موثقة؛ الهام→إشعار (يؤجل لـDigest في ساعات الهدوء أو عند استنفاد الميزانية)؛ المتوسط→اقتراح؛ الرخيص→Digest مجمّع.
- `build_daily_brief()`: Brief بلا موديل يبني فوق `loky_briefing.build_briefing` — نفس مبدأ الصدق («غير متاح» للغائب، صفر اختراع بيانات).

### 2.4 `modules/integration/veio_connectors.py` (جديد)
- عقد `ConnectorProvider` + `AppCatalog` (بحث) + `ActionRegistry` (كل فعل بوصفه وصلاحيته و`destructive`) + `TriggerRegistry` (webhook/poll/push).
- `McpConnectorProvider`: يغلّف **أي عميل MCP قائم** (list_tools/call_tool) في العقد الموحد — بلا شبكة في هذه الطبقة.
- `ConnectionManager`: اتصالات (مزود، حساب) بمراجع رموز لا أسرار خام؛ الإبطال يمحو المرجع مع الاتصال.
- `VeioIntegrationHub.call_action()`: **فشل مغلق بلا بوابة** — `authorize` محقونة من luna_gate تُستدعى بوصف الفعل الدقيق (بصمة المدخلات) قبل أي استدعاء مزود + `RateLimiter` + `retry_with_backoff` (المؤقت يُعاد، النهائي فورًا).

### 2.5 `modules/core/veio_approval_inbox.py` (جديد)
- `ApprovalRequest`: الفعل الدقيق + الهدف + ملخص البيانات + الصلاحية + المصدر + انتهاء صلاحية.
- الموافقة تُمنح **داخل PermissionManager** بموافقة once مربوطة بوصف الفعل حرفيًا — فالإبطال المركزي (طوارئ/جلسة) يمنع فورًا حتى بعد الموافقة هنا.
- `authorize(request_id)`: البوابة الوحيدة قبل التنفيذ — ترفض المدخلات المعدلة وتستهلك الموافقة مرة واحدة (fail-closed).

### 2.6 `modules/core/veio_durable_runner.py` (جديد)
- `DurableTask/DurableStep` مع **حفظ JSON لكل خطوة** قبل التنفيذ وبعده.
- retry أُسّي للأخطاء المؤقتة فقط (النهائية ValueError/KeyError/TypeError تفشل فورًا)؛ تجاوز الحد = **dead-letter** يرفض التشغيل حتى تدخل صريح.
- `resume_task()` يستأنف من القرص — الخطوات المكتملة لا تُعاد (مثبت باختبار محاكاة انهيار عملية بـSystemExit).
- pause/cancel فوري بين الخطوات وأثناءها؛ مفردات الحالة مشتقة من `foundation.tasks` (لا قاموس مواز).

### 2.7 `modules/host/veio_background_host.py` + `modules/host/` (جديد)
- `BackgroundHost`: يجمع الناقل + الاستقبال + القاضي + صندوق الموافقات + المشغّل الدائم — **بلا PySide إطلاقًا**.
- مصادر الأحداث **محقونة** (`register_poll_source`) — بلا شبكة افتراضيًا؛ فشل مصدر مرصود لا صامت.
- `run_forever()` نقطة تشغيل لخدمة Windows مستقبلًا + `python -m modules.host.veio_background_host` للتجربة اليدوية.
- الربط في main.py: **اختياري ومعطل افتراضيًا** (`VEIO_BACKGROUND_HOST=1`)، يبدأ قبل حلقة الأحداث ويتوقف عبر `aboutToQuit` — فشل البدء مرصود ولا يوقف التطبيق.

## 3. ما لم يُنفذ من التقرير ولماذا (صدق كامل)

| البند | السبب |
|---|---|
| موصلات Gmail/Drive/Slack/Notion الفعلية (OAuth) | تحتاج حسابات المستخدم ومفاتيح — لا يمكن إنشاؤها أو اختبارها من هنا؛ العقد والبنية جاهزة (`ConnectorProvider`) وإضافة موصل = تسجيل مزود |
| Webhook Receiver عام + Relay سحابي | يتطلب endpoint خارجي — القرار المعماري في التقرير نفسه يحذر من فتح منافذ؛ Polling المحققون هو البداية الآمنة |
| UIA تفاعلي + Win32/WinCOM (P1-7) | Windows فقط — لا يمكن بناؤه ولا اختباره في بيئة Linux؛ مرجع UFO² موثق للتطبيق على جهاز Windows |
| Cloud computer / Android node / محررات Office حية (P2) | خدمات خارجية وقرارات منتج تحتاج قرار المالك (تكلفة ONLYOFFICE/سحابة) |
| لوحة المهام الحية (UI) | دفعة واجهات قادمة — بنيت أحداث الحالة (`durable.task_updated`, `approval.requested`) بحيث تستهلكها الواجهة لاحقًا بلا تغيير الخدمات |

## 4. القياس

| القياس | الأساس (origin/main) | بعد الدفعة |
|---|---|---|
| فشل/أخطاء المجموعة الكاملة (Linux، بيئة معاد إنشاؤها) | 13 (كلها أخطاء جمع بيئية مسبقة) | **13 — مطابق نصًا، صفر جديد** |
| اختبارات جديدة | — | **50/50 تمر** (3 ملفات) |
| `ruff check` على كل الجديد + main.py | — | **يمر** |
| `py_compile` لكل ملف جديد + main.py | — | **سليم** |
| اختبارات الأساس الموجودة (foundation/integration) | 124 تمر + 1 skip بيئي | **124 تمر + 1 skip** |

## 5. ما يحتاج تجربة Windows يدوية (§10.3)

- `set VEIO_BACKGROUND_HOST=1` ثم تشغيل التطبيق: التحقق من بدء الخيط وإيقافه عند إغلاق النافذة (سجل `background_host_started` في audit).
- `python -m modules.host.veio_background_host` على Windows: دورة بلا أحداث مسجلة يجب أن تعمل بلا شبكة.
- تجربة `BackgroundHost` مع مصدر حقيقي (ملفات محلية) قبل ربط أي مزود خارجي.
