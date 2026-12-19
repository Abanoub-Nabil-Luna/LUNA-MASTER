# المرحلة 1 — عقود ملكية خدمات التشغيل في VEIO

**الحالة البرمجية:** استكمال المرحلة موجود على فرع مستقل؛ قبول CI النهائي ما زال مطلوبًا.  
**نطاق المنتج:** تطبيق VEIO المكتبي على Windows فقط.  
**حالة البيانات:** لا ترحيل تلقائي ولا حذف ولا دمج بين مخازن المستخدم.

## 1. سجل الدمج وحدود التسليم

- PR #496 أُنشئ بالدفعة التأسيسية الأولى ثم دُمج في `main` بتاريخ 19 ديسمبر 2026 عند 01:47:42 UTC، بواسطة حساب المستودع `Abanoub-Nabil-Luna`. commit الدمج: `23f8923fdd4b3840ea5ceaaa6a696fa7a221e95d`.
- استكمال المرحلة بعد الدمج موجود على الفرع `architecture/phase1-runtime-ownership-contracts-20261219` عند commit `de31455222f9549c728a966c7c8a234b0df71eee`.
- المقارنة مع `main` بعد الدمج تُظهر 38 commit إضافيًا و13 ملفًا متغيرًا. يجب تقديم هذه التغييرات في PR متابعة مسودة منفصل؛ لا تُدمج تلقائيًا.

## 2. قاعدة الملكية

القاعدة هي مشاركة **نفس كائن الخدمة** عند وجود مالك واحد، وليس إنشاء نسخ متطابقة أو متشابهة في الإعدادات. أضيفت واجهات Python بنمط `Protocol` مع تحقق وقت التشغيل من أن الكائن يحقق الواجهة المطلوبة.

| المجال | المالك الفعلي | العقد/التحقق |
|---|---|---|
| ناقل الأحداث | `AppFoundation.bus` | `EventBusPort`، والتحقق من الهوية في الجسر والمضيف ولوحة المهام |
| الصلاحيات | `AppFoundation.permissions` | `PermissionManagerPort`، ويجب أن تستخدمه بوابة التنفيذ وصندوق الموافقات |
| بوابة التنفيذ | بوابة واحدة ينشئها `AppFoundation.create_execution_gate()` | `ExecutionGatePort`، وفحص واجهة `luna_gate` |
| سجل الخدمات | `AppFoundation.registry` | `ServiceRegistryPort`، والتحقق أن `get()` يعيد نفس الكائنات المالكة |
| السجل المنظم | `AppFoundation.logger` | `StructuredLoggerPort`؛ يُغلق بعد رسالة الإيقاف |
| توجيه النماذج | كائن `ModelRouter` الفعلي في `main.py` | `RouterAdapter` يلف الكائن نفسه ولا ينشئ موجّهًا ثانيًا |
| سياق المحادثة | الدالة `build_model_context` الحالية | `ContextMemoryAdapter`؛ ليست ذاكرة دائمة |
| إعدادات المستخدم | `PartialFeatureSuite` وملف `partial_features.json` | `SettingsAdapter` يقرأ ويكتب عبر المالك الحالي |
| التحقق من الإعدادات | `modules.foundation.config` | `ConfigurationAdapter` فوق `validate_config` و`load_validated_config` |
| لقطة الذاكرة الموحدة | `FOUNDATION.memory.store` | `JsonSnapshotStorePort` فوق `AtomicJSONStore.read/write` |
| سجل جلسات المحادثات | `SessionEventStore` | `IntegrityCheckedJournalPort` مع بقاء JSON snapshot مصدر التوافق |
| سجل دورة حياة الوكيل | `AgentTaskLifecycle` | `IntegrityCheckedJournalPort`، مع بيانات تشغيلية لا تحفظ prompts أو معاملات الأدوات |
| أدوات الوكيل | `ToolAgent.tool_registry` الخاص بالمهمة | `ToolRegistryPort`، والتحقق من تطابق خريطة الأدوات مع السجل والنطاق |
| المضيف الخلفي | `BackgroundHost` | نفس الناقل ومدير الصلاحيات، و`ApprovalInbox` و`DurableRunner` مرتبطان بهما |
| تنفيذ الوكيل الدائم | `AgentExecutionRuntime` | نفس المضيف والمشغّل وصندوق الموافقات وسجل دورة الحياة والمنسّق المعلّق بالمضيف |
| واجهة المهام | `TaskBoard` | مرآة أحداث فقط على ناقل المضيف؛ لا تنفذ المهام ولا تمنح الموافقات |

## 3. ملفات العقود المضافة

- `modules/foundation/interfaces.py`: واجهات الخدمات المشتركة: الأحداث، الصلاحيات، بوابة التنفيذ، مزود النموذج، سياق المحادثة، الأدوات، الموافقات، المشغّل الدائم، إعدادات المستخدم، التكوين، مخازن JSON وسجلات SQLite، سجل الخدمات والـlogger.
- `modules/integration/bootstrap.py`: تسجيل المالكين الفعليين في `AppFoundation`، ومهايئات Router/Context/Settings/Configuration، وبوابة تنفيذ واحدة فقط.
- `modules/integration/runtime_contract.py`: تحقق هوية الخدمات وروابط `BackgroundHost` و`AgentExecutionRuntime` وسلامة سجلات SQLite.
- `main.py`: ربط الخدمات والتحقق منها عند تركيب التطبيق. قراءات `privacy_mode` تمر عبر `_veio_setting()` بعد إنشاء `AppFoundation` مع fallback إلى المالك القديم قبل التهيئة.
- `modules/core/agents/luna_task_orchestrator.py` و`modules/host/veio_background_host.py` و`modules/core/safety/veio_approval_inbox.py` و`modules/core/features/veio_durable_runner.py`: كشف مراجع قراءة فقط للمالكين المطلوبين للتحقق من الهوية.
- `modules/services/chat_runtime.py`: إتاحة سجل جلسات SQLite الحالي لفحص عقده من دون تغيير JSON snapshot.
- `tests/test_runtime_wiring_contract.py`: اختبارات ربط المالكين ورفض الكائنات المنفصلة، بما في ذلك إعدادات الخصوصية والمزود وسياق المحادثة وسجلات SQLite وصندوق الموافقات والمشغّل الدائم.
- `.github/workflows/quality-gates.yml`: إضافة تشغيل اختبارات عقود الأساس صراحةً ضمن بوابة الجودة.

## 4. حدود التوافق التي يجب الحفاظ عليها

1. `LOKYFoundation` يظل مالك خدماته القديمة: الذاكرة الموحدة وإرشادات النظام وملف موارد الجهاز والكتالوج. لا يُستبدل بـ`AppFoundation`.
2. `modules.core.luna_event_bus.EventBus` يظل منفصلًا؛ واجهته `emit` مختلفة عن `publish` في ناقل الأساس.
3. `chats.json` يظل لقطة التوافق ومصدر الاسترداد؛ دفتر SQLite يثري سجل الأحداث ولا يحل محله.
4. `AgentTaskLifecycle` و`AgentJobRegistry` و`DurableRunner` و`TaskBoard` ليست نسخًا مكررة؛ لكل منها وظيفة ومالك بيانات مختلف.
5. `ApprovalInbox` واجهة تنسيق لطلبات الموافقة؛ `PermissionManager` يظل مصدر قرار الصلاحية المركزي.
6. لا تُعامل بروتوكولات الواجهات كخدمات تنفيذ جديدة. هي حدود نوعية فوق المكونات الموجودة.
7. لا تغيير في مستويات المخاطر أو سياسة الموافقات أو صيغة البيانات أو آلية تخزين المستخدم.

## 5. اختبارات القبول المطلوبة

يُغلق العمل فقط بعد الحصول على نتائج فعلية ناجحة للآتي:

- `tests/test_runtime_wiring_contract.py`
- `tests/test_integration_bootstrap.py`
- `tests/test_foundation_contracts.py`
- `tests/test_foundation_events_tasks.py`
- `tests/test_foundation_security_infra.py`
- اختبارات أدوات الوكيل وسجل المهام و`BackgroundHost` و`TaskBoard` و`SessionEventStore`.
- Ruff وArchitecture Guards وSecurity Scan.
- Windows release acceptance واختبار Qt الأصلي.
- المجموعة الكاملة لاختبارات Python على Windows.

**النتيجة الحالية:** لا تُكتب «مكتملة» قبل وصول تشغيلات CI الجديدة على commit المتابعة. نجاح فحص مستقل لا يثبت نجاح المرحلة كلها.

## 6. قيد إصدار Windows منفصل

كان اختبار تشغيل `VEIO.exe` المعبأ على `main` قبل هذه التغييرات يفشل بالرمز `-1073741819`، مع نجاح بناء الملفات والتحقق منها. تكرر الفشل في تشغيل الفرع الأول، لذلك يُعامل كعائق إصدار سابق يحتاج تشخيصًا مستقلًا؛ ولا يُنسب لعقود المرحلة 1 من دون دليل. لا تعتبر حزمة Windows جاهزة للتوزيع حتى ينجح اختبار الإقلاع وZIP وSHA256.
