# التصميم المعماري لرفيق VEIO — نظام #21 (communication_manager)

> حالة الوثيقة: مكتوبة من قراءة الكود الفعلي على فرع `feat/companion-attachments-s21`.
> الاختبارات المذكورة **لم تُشغَّل آليًا** (CI محجوب بفوترة الحساب)؛ أوامر التشغيل الدقيقة
> في `COMPANION_S21_TESTING_GUIDE_AR.md`.

هذه الوثيقة تشرح: الطبقات، القرارات المعمارية (والبديل المرفوض لكل قرار)، عقود
الوحدات، التدفقات الرئيسية، المخاطر المفتوحة، وخطة المتابعة. الهدف أن يستطيع أي
مطوّر يقرأ الفرع أن يفهم "لماذا هكذا" دون حفر في التاريخ.

---

## 1. نظرة عامة

النظام يربط جهاز Android رفيقًا بخادم LUNA المحلي على كمبيوتر المالك:

```
┌─────────────────────────┐        localhost/LAN/Tailscale        ┌──────────────────────────┐
│  رفيق Android           │  ──────────────────────────────────►  │  خادم loky_link.py       │
│  (Kotlin JVM-pure       │        HTTP + HMAC-SHA256             │  (بايثون قياسي)          │
│   منطق + عقد نقل)       │  ◄──────────────────────────────────  │  بلا اعتماديات خارجية    │
└─────────────────────────┘        استجابات JSON مغلقة          └──────────────────────────┘
```

مبدآن حاكمان:

1. **كل المنطق القابل للاختبار JVM خالص** في `apps/android/app/src/main/java/com/veio/companion/data/`
   — لا يعتمد أي صف من هذه الصفوف على Android SDK: مدخلات رقمية/نصية، زمن محقون،
   قرارات مغلقة. طبقة Android (أذونات، WorkManager، Notifications) تستهلك هذه الصفوف
   ولا تعيد تفسير قراراتها.
2. **الخادم fail-closed في كل بوابة**: نطاق غير ممنوح → 403، معالج مفقود → 503،
   حمولة فاسدة → 400، توقيع مكرر/غائب → 401. لا مسار يفتح افتراضيًا.

---

## 2. الطبقات والمسؤوليات

### 2.1 طبقة العقد المشتركة (الخادم)

| الوحدة | المسؤولية | حدود صريحة |
|---|---|---|
| `loky_link.py` | الخادم: مسارات /v1/*، إقران، توقيع، نطاقات | loopback افتراضيًا؛ أجهزة نطاقات ممنوحة من المالك فقط |
| `loky_link_security.py` | عقد توقيع HMAC (طابع زمني + نونس + تسلسل) | فشل مفتوح على أي توقيع غائب/مكرر |
| `loky_link_storage.py` | تخزين الرسائل الصوتية (JSONL + ملفات) | قائمة بيضاء صوتية، حدود قبل/بعد base64 |
| `loky_link_uploads.py` | تخزين المرفقات العامة (صور/PDF) | توقيع سحري إلزامي + مطابقة النوع المصرح |
| `loky_companion_notifications.py` | سجل إشعارات الرفيق (المصدر الافتراضي لمسار الإشعارات) | 500 حد أقصى، تعليم مقروء بإعادة كتابة ذرية |
| `loky_link_chat_history.py` | محفوظات شات الرفيق | 4000 حرف مطابق لـMAX_TEXT، دوران ذري |
| `loky_link_audit.py` | سجل تدقيق الأحداث | أنواع مغلقة + تنقية حتمية للرموز/المفاتيح |
| `loky_link_battery.py` | تقارير البطارية وسياسة الخفض | تصنيف مطابق حرفيًا لمستويات العميل |
| `loky_link_prune.py` | تقليم قديم + ضغط فهارس | لا يحذف ما لا يفهمه |
| `loky_link_backups.py` | نسخ/استعادة البيانات النصية | أسماء آمنة فقط، سعة دورية 20 نسخة |

### 2.2 طبقة القرار (Kotlin JVM-pure)

مقسمة حسب الوظيفة — كل صف قرار واحد قابل للفحص:

- **الاتصال**: `ConnectionHealthMonitor` (قاطع دارة)، `ConnectionProfile` (بيئات
  وقواعد قبول مضيف)، `LocalEndpointCatalog` (كتالوج مسارات مطابق للخادم)،
  `SignedRequestPolicy` (نص قانوني مطابق للخادم).
- **المرفقات**: `AttachmentPickerModel` (اختيار)، `AttachmentCompressionPlanner`
  (خطط ضغط)، `UploadPayloadBuilder` (بناء حمولة بعقد الخادم)،
  `AttachmentUploadPipeline` (تخطيط دفعة)، `UploadQueue` + `UploadQueuePersistence`
  (طابور ينجو من الإغلاق)، `MediaGalleryModel` (معرض ما أُرسل).
- **الصوت**: `VoiceRecorderStateMachine`، `VoiceLevelGate`، `VoiceDraftManager`
  (حدود مطابقة للخادم: 10 دقائق / 4MB base64).
- **الإشعارات**: `PushNotificationGate` (fail-closed بموافقة موثقة)،
  `NotificationPreferences` (لكل مصدر)، `NotificationDeduplicator` (بصمات LRU)،
  `NotificationFeed` (عرض).
- **المزامنة الخلفية**: `SyncScheduler` (فترات تكيفية)، `BackgroundSyncPolicy`
  (قرار نهائي)، `BatteryAwareThrottle` (حجم الدفعة)، `RetryBudget` (دلو رموز).
- **الجلسة والإعدادات**: `ChatSessionStore`، `CompanionSettingsModel`،
  `DeviceEventsJournal`، `DataUsageMeter`، `PairingCodeEntry`.

### 2.3 طبقة Android (خارج هذا الفرع عمدًا)

أذونات التسجيل، WorkManager، NotificationManager، وCamera/File picker — كلها
نقاط تتطلب جهازًا حقيقيًا للتحقق. قرار معماري: **لا يُكتب كود Android SDK في
هذا الفرع** لأنه لا يمكن اختباره JVM وسيصبح دينًا غير مُتحقق منه. القائمة
الصريحة لبقاء هذا العمل في `COMPANION_DEVICE_ACCEPTANCE_CHECKLIST_AR.md`.

---

## 3. القرارات المعمارية (وبدائلها المرفوضة)

| # | القرار | البديل المرفوض | السبب |
|---|---|---|---|
| د1 | زمن محقون في كل صف قرار (clock/now parameter) | `System.currentTimeMillis()` مباشر أو `Date()` | الاختبار الحتمي بلا `Thread.sleep`؛ جدران الحائط سبب رئيسي لتقادم الاختبارات |
| د2 | عقود حدود مكررة بين العميل والخادم بقيم رقمية حرفية (4MB، 4000، 10 دقائق) | ملف تبعيات مشترك أو حزمتي إصدار | العميل Kotlin والخادم بايثون — لا منصة مشتركة؛ التكرار الموثق أصدق من سحر غير محقق |
| د3 | JSON Lines للفهارس مع دوران ذري (‎.part ثم os.replace) | SQLite أو JSON واحد كبير | لا تبعيات جديدة على الخادم؛ التعطل أثناء الكتابة لا يفسد الملف القديم؛ الفحص بالسطور يعزل السطر التالف |
| د4 | قوائم بيضاء مغلقة لكل شيء (MIME، أنواع أحداث، اتجاهات، مصادر) | تحقق "ليس في القائمة السوداء" | القائمة السوداء دائمًا متأخرة عن المخترعين؛ الرفض الافتراضي فلسفة النظام كلها |
| د5 | توقيع سحري (magic bytes) إلزامي للمرفقات | الاعتماد على MIME المصرح من العميل | العميل قد يُنتحل؛ التوقيع لا يُكذب |
| د6 | أسماء ملفات مولدة داخليًا (uuid hex) والاسم الأصلي في الفهرس فقط | حفظ بالاسم الأصلي منقّى | أي نقطة التقاء بين نص مستخدم ونظام ملفات هي مصدر ثغرات تاريخي؛ لا داعي لها أصلًا |
| د7 | سجل تدقيق بتنقية حتمية قبل الإلحاق | سجل خام + تنقية عند القراءة | القراءة تُنسى دائمًا؛ التنقية عند الكتابة تجعل التسرب مستحيلًا بنيويًا |
| د8 | `notifications:read` و`attachments:send` نطاقات **غير افتراضية** | إضافة للنطاقات الافتراضية | إذن المالك الصريح لكل جهاز عقد أصلي في النظام؛ التوسع الافتراضي يخرق كتالوج التدقيق |
| د9 | معالجات افتراضية (voice/attachments/notifications) تُسجل فقط عند غياب معالج التطبيق | فرض المعالج أو إلغاء المسار | التوافق: التطبيقات التي تمرر معالجها تبقى مالكة القرار؛ الصمت (503) بديل آمن |
| د10 | JVM-pure فقط لهذا الفرع | كتابة طبقة Android UI كاملة | لا جهاز للتحقق هنا؛ كل سطر Android غير مُختبر هو التزام كاذب — بند القبول الجهازي موثق بدل ذلك |
| د11 | `RetryBudget` مشترك عبر المسارات | إعادة محاولة لكل مسار مستقلة | القصف المتراكم (death by a thousand retries) يظهر فقط في المجموع |
| د12 | النص القانوني للتوقيع معاد بناؤه حرفيًا في العميل (`SignedRequestPolicy`) وموثق في الخادم | تسلسل مخصص لكل طرف | التوثيق المزدوج الصريح أفضل من مكتبة مشتركة غير قابلة للمشاركة؛ أي انحراف يكتشفه الاختبار العقدّي |

---

## 4. التدفقات الرئيسية

### 4.1 رفع رسالة صوتية

```
[شاشة التسجيل] VoiceRecorderStateMachine (IDLE→RECORDING→READY، حد 10د آلي)
      │ بايتات خام
      ▼
VoiceDraftManager.finish()  ──رفض: >10 دقائق / >4MB / MIME غريب──► رسالة عربية
      │ مسودة READY
      ▼
UploadPayloadBuilder.buildVoicePayload()  ──base64──► جسم ≤ 6MB
      │
      ▼
SignedRequestPolicy.precheck()  ──نص قانوني──► RequestSigning (ترويسات HMAC)
      │
      ▼
VeioApiClient → POST /v1/voice  (نطاق voice:send)
      │
      ▼
[الخادم] _require_device_scope → handler("voice_note") → LinkAttachmentStore.save_voice_note
      │                                              (توقيع سحري صوتي + حدود)
      ▼
200 {"ok": true, ...}  →  VoiceDraftManager.markUploaded()
فشل؟ → ConnectionHealthMonitor.recordFailure + UploadQueue إعادة جدولة + RetryBudget
```

### 4.2 رفع دفعة مرفقات شات

```
AttachmentPickerModel (صور+PDF فقط، 4 كحد أقصى، 3MB/7MB خام)
      │
      ▼
AttachmentUploadPipeline.planBatch()  ──تخطيط: SEND_AS_IS / RECOMPRESS / REJECT──┐
      │ مجموع base64 ≤ 4×4MB                                                    │
      ▼                                                                          ▼
BatteryAwareThrottle.allowedChunkBytes()  ──أجزاء──► UploadPayloadBuilder  REJECTED مع أسباب عربية
      │
      ▼
POST /v1/attachments (نطاق attachments:send — غير افتراضي)
      │
      ▼
[الخادم] attachments_upload() → LinkUploadStore.save_batch()
      │        (قائمة بيضاء MIME + magic + حدود + أسماء uuid)
      ▼
200 {"attachments": [...]}  →  MediaGalleryModel.ingest() → عرض معرض محلي
```

### 4.3 سحب الإشعارات

```
GET /v1/notifications (نطاق notifications:read — غير افتراضي، limit 1..100)
      │
      ▼
[الخادم] handler("notifications_recent") ──غياب──► 503 fail-closed
      │ وجوده: معالج التطبيق أو CompanionNotificationStore.recent (الافتراضي)
      ▼
[العميل] PushNotificationGate.evaluate(settings, ...)
      │ معطل → Suppress("disabled")        ساعات هدوء → Suppress("quiet_hours")
      │ مكرر → Suppress("duplicate")       (بصمة SHA-256 بنافذة 120 ثانية)
      ▼
Decision.Show(title مقصوص 60, body مقصوص 140) → DeviceEventsJournal.append
```

### 4.4 المزامنة الخلفية المحدودة بالبطارية

```
[WorkManager يوقظ العامل]
      │
      ▼
BackgroundSyncPolicy.decide(Input)
  ├─ الخلفية غير مفعلة إعداداتًا ──────► Skip("background_sync_disabled")
  ├─ وضع توفير وبلا شاحن ────────────► Skip("power_saver")
  ├─ بطارية < 15% وبلا شاحن ─────────► Skip("battery_floor")
  ├─ نافذة هدوء الإعدادات ───────────► Skip("quiet_hours")
  ├─ فشل متتالٍ ≥ 4 ─────────────────► Skip("failure_pause")
  └─ SyncScheduler.decide(battery, hour)
        ├─ Wait (نافذة صمت/تراجع) ───► Skip("scheduler_wait")
        └─ SyncNow ──► RetryBudget.trySpend() ──رفض──► Skip("budget")
                            │ سماح
                            ▼
                  مزامنة فعلة + DataUsageMeter.record + DeviceEventsJournal
```

---

## 5. عقود الحدود (قائمة قيمة واحدة للمصدرين)

هذه الأرقام **مقصودة متطابقة** في الطرفين؛ أي تعديل يجب أن يمس الجانبين:

| الحد | القيمة | الخادم | العميل |
|---|---|---|---|
| نص الشات | 4000 حرف | `MAX_TEXT` | `ChatSessionStore` (require) |
| الرسالة الصوتية | 10 دقائق | `MAX_VOICE_MS` | `VoiceRecorderStateMachine`، `VoiceDraftManager` |
| الصوت بعد base64 | 4MB | `MAX_VOICE_B64` | `UploadPayloadBuilder.Config.maxVoiceB64Bytes` |
| الصورة/PDF بعد base64 | 4MB | `MAX_IMAGE_B64` | `UploadPayloadBuilder.Config.maxImageB64Bytes` |
| عدد مرفقات الشات | 4 | `MAX_IMAGES` | `UploadPayloadBuilder.Config.maxImages` |
| دفعة المرفقات (جسم) | 20MB | `MAX_BODY_ATTACHMENTS` | مشتقة (4×4MB + ترويسات) |
| صورة خام | 3MB | `MAX_UPLOAD_RAW` | `AttachmentPickerModel`/`AttachmentCompressionPlanner` |
| الصوت المسموح | ogg/mp4/mpeg/webm | `_VOICE_MIMES` | نفس القائمة في `UploadPayloadBuilder` |
| المرفقات المسموحة | jpeg/png/webp/pdf | `_IMAGE_MIMES` | نفس القائمة |
| حد القراءة للإشعارات | 1..100 | مسار `/v1/notifications` | `NotificationFeed` |
| أبجدية كود الإقران | 6 أحرف بلا I1O0 | `_CODE_ALPHABET` | `PairingCodeEntry.ALPHABET` |
| عتبات البطارية | 10% / 25% | `loky_link_battery.classify` | `SyncScheduler`/`BatteryAwareThrottle` |

---

## 6. المخاطر المفتوحة (بصراحة)

1. **لا اختبار HTTP حقيقي**: كل اختبارات الخادم تستدعي الطرق مباشرة أو تفحص
   مراسٍ نصية؛ دورة HTTP كاملة عبر `ThreadingHTTPServer` تحتاج بنية اختبار
   بمقابس محلية — متعمد التأجيل لأنها تحتاج إدارة منافذ وعمليات، وهي قائمة
   متابعة بعد هذا الفرع.
2. **طبقة Android غير مكتوبة**: من الواضح ومن المعلن — القائمة الجهازية
   (`COMPANION_DEVICE_ACCEPTANCE_CHECKLIST_AR.md`) هي حقيقة النظام الحالية.
3. **الحدود مكررة نصيًا**: قرار د2 يقبل التكرار؛ الخطأ البشري في مزامنة
   تعديل حد بين الطرفين وارد، ويُخفف باختبارات "عقد" تفحص القيم المعلنة
   من كلا الطرفين (مثل `test_catalogSizeStable` واختبارات الحدود).
4. **الإشعارات الفورية (push سحابية) غير موجودة عمدًا**: كل شيء سحب (pull)
   من الخادم المحلي عبر مزامنة دورية مقيدة — لا خدمات سحابية ولا مفاتيح
   FCM، وهذا جوهري للخصوصية وليس نقصًا مؤقتًا.
5. **ترميز base64 في الذاكرة**: `UploadPayloadBuilder` يرمز كامل المرفق دفعة
   واحدة؛ مرفق 4MB يصبح ~5.3MB سلسلة في الذاكرة. مقبول لحدودنا الحالية،
   والبديل (تيار مقسم) يحتاج تغيير عقد الخادم أيضًا — مؤجل موثق.

---

## 7. خطة المتابعة بعد هذا الفرع

1. اختبار HTTP حقيقي بمقابس loopback مؤقتة (بدء الخادم على منفذ صفر).
2. طبقة Android الرقيقة: ملفات ربط فقط (Activity/Worker تستدعي صفوف
   القرار)، مع قائمة القبول الجهازية بندًا بندًا.
3. تيار base64 مقسم للرفوق الكبيرة على الطرفين معًا.
4. دمج `CompanionChatHistory` كمعالج افتراضي لمسار `/v1/history` على غرار
   نمط الإشعارات (نفس المراسٍ الموثقة).
5. تعميم `prune_store` على محفوظات الشات والسجل التدقيقي (جدولة أسبوعية).

---

*الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب). كل جملة في
هذه الوثيقة قابلة للتحقق من قراءة الكود على هذا الفرع مباشرة.*
