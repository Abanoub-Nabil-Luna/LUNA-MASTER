# دليل تشغيل اختبارات نظام #21 — رفيق VEIO والخادم المحلي

> **الصدق أولًا:** الاختبارات في هذا الفرع **مكتوبة ولم تُشغَّل آليًا**.
> CI محجوب بفوترة الحساب على المستودع الخاص. هذا الدليل هو الأمر الدقيق
> الذي يجب تشغيله يدويًا، وما يجب أن يحدث عند النجاح. لا تؤمن بجملة هنا
> دون أن تشغلها بنفسك.

---

## 1. المتطلبات

| الجانب | المطلوب | ملاحظة |
|---|---|---|
| بايثون | 3.10+ | `python3 --version`؛ لا حزم خارجية للخادم ولا للاختبارات |
| JVM | JDK 17+ | لاختبارات `src/test` بجرّ JVM فقط — **لا جهاز ولا محاكي** |
| Gradle | gradle wrapper الموجود في `apps/android` | أول تشغيل ينزّل التوزيعة (شبكة مطلوبة مرة واحدة) |

---

## 2. تشغيل اختبارات الخادم (pytest)

كل الأوامر من جذر المستودع. النمط: `pytest <ملف> -q` ثم اقرأ المخرجات.

### 2.1 دفعة كاملة واحدة

```bash
python3 -m pytest \
  tests/test_loky_companion_notifications.py \
  tests/test_loky_link_uploads.py \
  tests/test_loky_link_attachments.py \
  tests/test_loky_link_notifications_default.py \
  tests/test_loky_link_prune.py \
  tests/test_loky_link_backups.py \
  tests/test_loky_link_audit.py \
  tests/test_loky_link_chat_history.py \
  tests/test_loky_link_battery.py \
  -q
```

**المتوقع عند النجاح:** `N passed` بلا أخطاء أو تحذيرات ```deprecation``` من
كودنا. عند الفشل: `pytest -x <الملف الفاشل>` للتوقف عند أول فشل ثم اقرأ
الأسباب — كل اختبار يشرح مرساه في اسمه.

### 2.2 ما يتحقق منه كل ملف

| ملف الاختبار | الوحدة المختبرة | أهم الضمانات |
|---|---|---|
| `test_loky_companion_notifications.py` | `loky_companion_notifications.py` | الإلحاق بحد 500، التنقية قبل الكتابة، القراءة المعكوسة، تعليم المقروء بإعادة كتابة ذرية (‎.part + os.replace)، معالجة سطر فاسد دون انهيار |
| `test_loky_link_uploads.py` | `loky_link_uploads.py` | قائمة بيضاء MIME مغلقة، مطابقة التوقيع السحري، الحدود قبل وبعد base64، أسماء uuid والاسم الأصلي في الفهرس فقط، رفض السعة الكلية |
| `test_loky_link_attachments.py` | `loky_link.py` (مراسٍ) | `MAX_BODY_ATTACHMENTS=20MB` معرف، معالج attachments_save مسجل كافتراضي قابل للاستبدال، مسار POST /v1/attachments معرف، نطاق attachments:send غير افتراضي |
| `test_loky_link_notifications_default.py` | `loky_link.py` (مراسٍ) | معالج notifications_recent مسجل افتراضيًا ويعيد من CompanionNotificationStore، المسار يستخدمه حرفيًا |
| `test_loky_link_prune.py` | `loky_link_prune.py` | التقليم حسب العمر، الاحتفاظ بالحد الأدنى، ضغط الفهرس لا يفقد السطور، الحقول غير المعروفة لا تُحذف |
| `test_loky_link_backups.py` | `loky_link_backups.py` | أسماء آمنة فقط (لا ../ ولا مطلقة)، حد 20 نسخة دوريًا، الاستعادة ترفض الاسم الغريب، محتوى الاستعادة مطابق بالبايت |
| `test_loky_link_audit.py` | `loky_link_audit.py` | أنواع الأحداث مغلقة، تنقية مفاتيح/رموز/حقل clientId قبل الإلحاق، رفض الأنواع غير المعروفة |
| `test_loky_link_chat_history.py` | `loky_link_chat_history.py` | حد 4000 حرف مطابق لـMAX_TEXT، دوران ذري، إزالة السطر الفاسد، الأحدث أولًا |
| `test_loky_link_battery.py` | `loky_link_battery.py` | تصنيف normal/low/critical عند 26/18/9% مطابق حرفيًا لعتبات العميل 25/10، تسجيل التقرير بعمر الكاش، رفض النسب الخارجة |

### 2.3 اختبارات المراسٍ في loky_link.py (حرجة)

`tests/test_loky_link_attachments.py` و`tests/test_loky_link_notifications_default.py`
يفحصان **نص المصدر** لـ`loky_link.py` بمراسٍ دقيقة (split يجب أن يعطي جزأين
بالضبط). هذه المقاربة تقاوم السلاسل الفرعية (مثل `build_X` يحتوي `X`) — إن
فشل أحد هذه الاختبارات فقد تغير المرسى نصيًا: راجع السطر المشار في رسالة
الفشل داخل `loky_link.py`.

---

## 3. تشغيل اختبارات العميل (JUnit JVM خالص)

من `apps/android`:

```bash
cd apps/android
./gradlew :app:testDebugUnitTest --tests "com.veio.companion.data.*" --info
```

أو ملفًا واحدًا (أسرع أثناء التطوير):

```bash
./gradlew :app:testDebugUnitTest --tests "com.veio.companion.data.ConnectionHealthMonitorTest" --info
```

**التقارير:** `app/build/reports/tests/testDebugUnitTest/index.html` — افتحه
في المتصفح؛ فشل يظهر مع الطريقة والتوقع الفعلي/المتوقع.

### 3.1 ما يتحقق منه كل ملف

| ملف الاختبار | الصف المختبر | أهم السلوكيات المثبتة |
|---|---|---|
| `ConnectionHealthMonitorTest` | `ConnectionHealthMonitor` | فتح/إغلاق الدارة بالحدود (10 فشل / 30 ثانية)، نصف النجاح للفتح، تجميد بعد الإغلاق مع مرور الزمن المحقون |
| `SyncSchedulerTest` | `SyncScheduler` | فترات تكيفية مع شاحن/بطارية/ساعة، تراجع أسي بسقف، قرار Wait بمحاذاة النافذة |
| `RetryAndDedupTest` | `RetryBudget` + `NotificationDeduplicator` | الدلو: تكلفة/شحن/سقف/وحدات متعددة؛ البصمات: نفس المحتوى داخل النافذة مكرر، اختلاف المصدر ليس تكرارًا، LRU يهجر |
| `AttachmentCompressionPlannerTest` | `AttachmentCompressionPlanner` | خطط SEND_AS_IS/RECOMPRESS/REJECT بأسباب عربية، حالة السقوط بحسبة 300MB ترفض قبل أي عمل |
| `VoiceSupportTest` | `VoiceLevelGate` + `VoiceDraftManager` | بوابات مستوى الصوت (أدنى/أقصى/ثرثرة)، حدود المسودة 10د/4MB مطابقة للخادم، انتقالات الحالة ورفض التكرار |
| `SettingsAndJournalTest` | `CompanionSettingsModel` + `DeviceEventsJournal` | مفاتيح الإعدادات (مزامنة/إشعارات/هدوء/نطاقات غير افتراضية)، السجل: تنقية + حدود + الحديث أولًا |
| `PayloadAndPersistenceTest` | `UploadPayloadBuilder` + `UploadQueuePersistence` | عقد الخادم (voice/images/attributes)، حدود base64، حفظ/تحميل الطابور وتخطي البنود الفاسدة دون انهيار |
| `CatalogAndProfileTest` | `LocalEndpointCatalog` + `ConnectionProfile` | 9 مسارات معرفة بطرقها ونطاقاتها، عدم افتراضية نطاقات الإرفاق/الإشعارات، قواعد قبول المضيف (localhost/127.0.0.1/10.0.0.0-8/192.168.0.0-16/خادم مضافة الاسم) ورفض الغريب |
| `SyncPolicyGateThrottleTest` | `BackgroundSyncPolicy` + `PushNotificationGate` + `BatteryAwareThrottle` | قرارات Skip بالأسباب العربية بالترتيب، البوابة fail-closed (تعطل/غائب → Suppress)، التقسيم: الحرج يمر أولًا |
| `ChatSessionStoreTest` | `ChatSessionStore` | 4000 حرف، تفريغ المحتوى المحقون، ترتيب الأحدث أولًا، دوران الحد 200، محو جهاز |
| `UploadPipelineGalleryTest` | `AttachmentUploadPipeline` + `MediaGalleryModel` | تخطيط الدفعة (قبول/ضغط/رفض بالأسباب)، سقف الجسم، المعرض: ترتيب زمني، ملء الرفض، الأنواع |
| `SigningAndPrefsTest` | `SignedRequestPolicy` + `NotificationPreferences` | النص القانوني حرفيًا، اتجاهات مغلقة، ترتيب الترويسات، التفضيلات لكل مصدر مع افتراضيات معقولة |
| `PairingAndUsageTest` | `PairingCodeEntry` + `DataUsageMeter` | 6 خانات، أبجدية بلا I1O0، لصق مع تطبيع، عدادات البايتات بالإجمالي + سجل آخر التفاعلات |
| `ConnectionHealthMonitorTest` (K1) | كما فوق | — |
| `SyncSchedulerTest` (K2) | كما فوق | — |

### 3.2 إعادة التشغيل المستمرة أثناء التطوير (اختياري)

```bash
./gradlew :app:testDebugUnitTest --continuous
```

يحرس المصادر ويعيد الاختبار عند كل حفظ — أوقفه بـ`Ctrl+C`.

---

## 4. تشغيل الخادم محليًا (للمعاينة اليدوية فقط)

```bash
# من جذر المستودع
python3 -c "
from modules.core.loky_link import LokyLink
s = LokyLink()
print('listening on', s.address)
s.serve_forever()
"
```

ثم من طرفية أخرى (curl لمسار الصحة):

```bash
curl -i http://127.0.0.1:$(python3 -c "print(8765)")/v1/ping
```

> **تحذير حدود الأمان:** هذا الفرع يضيف مسار `/v1/attachments` المحدود بنطاق
> `attachments:send` **غير الافتراضي** — الجهاز الذي لم يمنحه المالك صراحةً
> يتلقى 403. لا تستخدم الخادم على شبكة مفتوحة دون فهم ربطه بالمضيف.

---

## 5. ما **لا** يختبره هذا الفرع (عمدًا)

- أي سطر من طبقة Android SDK (أذونات، WorkManager، Notifications، الكاميرا) —
  يحتاج جهازًا فعليًا؛ القائمة: `COMPANION_DEVICE_ACCEPTANCE_CHECKLIST_AR.md`.
- دورة HTTP حقيقية عبر مقبس (الاختبارات تستدعي الطرق مباشرة) — قائمة متابعة.
- push سحابي (FCM) — غير موجود عمدًا؛ كل شيء سحب محلي.
- أداء تحت حمل حقيقي (آلاف المرفقات) — الحدود تصغّر المشكلة لكنها لا تحل محل قياس.
- APK: **لم يُبنَ APK في هذا الفرع ولا يمكن بناؤه هنا** — البناء يحتاج SDK Android محليًا.

---

## 6. بروتوكول الفشل المتوقع (عند التشغيل اليدوي)

1. `collectonly` أولًا لرؤية ما سيُجمع: `python3 -m pytest tests/ -q --collect-only | tail -5`.
2. فشل تجميع (ImportError) → غالبًا اسم ملف أو مرسى تغير؛ اقرأ السطر المشار.
3. فشل تأكيد → رسائل الاختبارات عربية وسببية؛ أكد بالمرسى إن كان اختبار مراسٍ.
4. لا تصلح فشلًا بتعديل التوقع نحو السلوك الفعلي دون فهم — إن كان السلوك صحيحًا
   فحينها عدّل الاختبار **وأذكر السبب** في رسالة الالتزام.

---

*كل أمر في هذا الدليل مكتوب ليُنسخ حرفيًا. الاختبارات مكتوبة ولم تُشغَّل آليًا
(CI محجوب بفوترة الحساب).*
