# المرحلة 1 — عقود ملكية خدمات التشغيل في VEIO

**حالة التنفيذ:** كود المرحلة 1 وعقودها المستهدفة مكتمل على فرع متابعة مستقل. قبول المستودع بالكامل ما زال محجوبًا باختبارات قديمة لا تخص الملفات المعدلة في هذه المرحلة.  
**نطاق المنتج:** تطبيق VEIO المكتبي على Windows فقط.  
**حالة البيانات:** لا ترحيل تلقائي ولا حذف ولا دمج بين مخازن المستخدم.  
**آخر commit للفرع (تحديث هذا التقرير):** `fae2dc6d97ee6b043c3ec7425e3897c498a3c002`.  
**آخر commit للكود الذي شغّل CI:** `068793b968cbdbc5db3e496783f297e988d6e4f1` (التغيير اللاحق في التقرير توثيقي فقط).  
**التسليم:** PR #497 مسودة مفتوحة وغير مدموجة.

## 1. سجل الدمج وحدود التسليم

- PR #496 أُنشئ بالدفعة التأسيسية الأولى ثم دُمج في `main` بتاريخ 19 ديسمبر 2026 عند 01:47:42 UTC، بواسطة حساب المستودع `Abanoub-Nabil-Luna`. commit الدمج: `23f8923fdd4b3840ea5ceaaa6a696fa7a221e95d`.
- استكمال المرحلة موجود على الفرع `architecture/phase1-runtime-ownership-contracts-20261219` في PR #497.
- مقارنة GitHub الحالية: الفرع متقدم 47 commit عن `main`، ومتغير في 14 ملفًا. يتضمن العدد تاريخ الدمج السابق والـcommits المتتابعة؛ لذلك يُستخدم عدد الملفات كحد تغييرات التسليم الفعلي.
- PR #497 مفتوح ومسودة (`draft=true`, `merged=false`)؛ لا يوجد دمج إلى `main` ضمن هذه المتابعة.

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

## 5. نتائج القبول الفعلية — commit `068793b9`

<badge>اختبارات المرحلة المستهدفة ناجحة</badge>

| الفحص | النتيجة |
|---|---|
| `tests/test_runtime_wiring_contract.py` + اختبارات bootstrap/unification المجمعة في خطوة المرحلة | **74 passed** |
| UI control audit regression | **11 passed** |
| Desktop accessibility/UI contracts | **290 passed** |
| Durable autonomous agent execution | **184 passed** |
| Ruff | **نجاح** |
| Security scan / Gitleaks | **نجاح** — run `50432982475` |
| Windows release acceptance | **نجاح** — run `50432982479`؛ يشمل Windows startup order، durable-agent wiring، Native Qt smoke وViolet Glass |
| VRoid source/license/Python syntax | **نجاح** — run `50432982479` |
| Dependency vulnerability audit | **نجاح** — run `50432982479` |
| Architecture / secrets / traceability suite | **1,700 passed / 52 failed** — run `50432982447` |
| Full Python suite diagnostic | ما زال قيد التشغيل في run `50432982497` عند آخر تحديث |
| Windows packaged EXE / ZIP / SHA256 | البناء قيد التشغيل في run `50432982479`؛ لم يُعلن قبول الحزمة |

### ما تعنيه الـ52 حالة الفشل

بعد إضافة تبعيات الاختبار الأساسية `mcp` و`httpx` و`PyYAML` إلى بيئة الجودة، اختفت حالات الفشل الناتجة عن نقص هذه المكتبات. المتبقي **52** حالة موزعة كالتالي:

| مجموعة الاختبارات | الفشل |
|---|---:|
| Provider lifecycle | 18 |
| Connection control plane | 8 |
| Connection access | 3 |
| OAuth flow guard | 3 |
| Integration policy profiles | 3 |
| Architecture guards | 2 |
| Connection diagnostics | 2 |
| Connection reconciler | 2 |
| OAuth diagnostics | 2 |
| Provider registry | 2 |
| Provider registry store | 2 |
| Connection activity | 1 |
| Provider catalog | 1 |
| Agent task lifecycle | 1 |
| Session event store | 1 |
| Built-in skill catalog | 1 |
| **الإجمالي** | **52** |

راجعت بصمات Git لملفات التنفيذ والاختبارات المقابلة لهذه المجموعات على `main` وعلى فرع المرحلة؛ الملفات التي ظهرت في هذه الفشلات متطابقة ولم تتغير ضمن PR #497. ومن أمثلة ذلك وحدات `provider_lifecycle` و`connection_control_plane` و`connection_policy` و`loky_skills` و`loky_extensions`، واختبارات هذه المجالات. كذلك فإن الوحدات العشر التي أشار إليها اختبارا `test_architecture_guards.py` هي نفسها حرفيًا في `main` وفرع المرحلة.

لذلك لا أصنف هذه الـ52 على أنها regressions أدخلتها المرحلة 1، ولا أضيفها إلى قوائم استثناء مخالفة لقواعد الحراسة. لكنها تظل **فشلًا فعليًا في بوابة الجودة الكاملة** وتحتاج معالجة مستقلة قبل وصف مستودع VEIO بالكامل بأنه أخضر.

### حكم المرحلة

- **تنفيذ عقود المرحلة 1 واختباراتها المستهدفة:** مكتمل وناجح.
- **قبول الجودة الكامل للمستودع:** غير أخضر بسبب 52 فشلًا في اختبارات أنظمة قديمة غير معدلة.
- **المجموعة الشاملة لبايثون وحزمة EXE:** لم تنتهيا بعد عند آخر تحديث.
- PR #497 يظل مسودة وغير مدموج حتى تُراجع بقية نتائج CI.

## 6. قيد إصدار Windows منفصل

كان اختبار تشغيل `VEIO.exe` المعبأ على `main` قبل هذه التغييرات يفشل بالرمز `-1073741819`، مع نجاح بناء الملفات والتحقق منها. تكرر الفشل في تشغيل الفرع الأول، لذلك يُعامل كعائق إصدار سابق يحتاج تشخيصًا مستقلًا؛ ولا يُنسب لعقود المرحلة 1 من دون دليل. لا تعتبر حزمة Windows جاهزة للتوزيع حتى ينجح اختبار الإقلاع وZIP وSHA256.
