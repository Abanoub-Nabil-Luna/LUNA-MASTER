# مرجع واجهات الرفيق المضافة/المثبتة — نظام #21

> يكمل `COMPANION_S21_API_REFERENCE_AR.md` الحالي. يغطي الوحدات الجديدة
> على هذا الفرع بعد آخر تحديث للمرجع. الكود هو المصدر؛ هذا ملخص.

## أ. مسارات الخادم (loky_link.py + وحداته)

| المسار | الطريقة | النطاق | الحالة على الفرع |
|---|---|---|---|
| `/v1/attachments` | POST | `attachments:send` (غير افتراضي) | معرف + معالج افتراضي + 20MB |
| `/v1/notifications` | GET | `notifications:read` (غير افتراضي) | معرف + معالج افتراضي (CompanionNotificationStore) |
| `/v1/companion/pulse` | GET | `messages:read` | معرف في loky_link.py (حمولته من CompanionPulse) |
| `/v1/voice`, `/v1/messages`, `/v1/history`, `/v1/events`, `/v1/companion/battery`, `/v1/ping` | كما كان | افتراضية | لم يغيّرها هذا الفرع |

## ب. وحدات الخادم الجديدة (بعد آخر مرجع)

| الوحدة | الوظيفة | نقطة الدخول الرئيسية |
|---|---|---|
| `loky_link_pulse.py` | حمولة النبضة بلا محتوى مستخدم | `CompanionPulse.payload()`، `build_default_counters()` |
| `loky_link_metrics.py` | عدادات يومية مجهولة | `CompanionMetrics.record/summary/totals/prune` |
| `loky_link_quota.py` | حصص يومية فشل مغلق | `CompanionQuota.check/consume/status/reset_day` |
| `loky_link_device_registry.py` | سجل الأجهزة والنطاقات | `register/grant_scope/revoke_scope/revoke_device/has_scope/list_devices` |

### عقد الحصص (أهم قرار)
`check()` قرار صرف بلا كتابة؛ `consume()` يحجز بعد القرار. هذا الفصل
يمنع "حجز ثم رفض" ويجعل اختبار القرار بلا آثار جانبية.

### عقد السجل
`has_scope(device, scope)` هو السؤال الوحيد الذي يستدعيه مسار الخادم؛
الجهاز المبطل يعيد false لكل نطاق فورًا — لا حاجة لمس ملفات أخرى.

## ج. صفوف العميل الجديدة (Kotlin JVM-pure)

| الصف | الوظيفة | القرار المغلق |
|---|---|---|
| `ServerContractTest` | عقد مزدوج كتالوج↔خادم | فشل صاخب عند أي انحراف |
| `CompanionDiagnosticsModel` | تقرير تشخيص نصي | خطوط ok/warn/bad مرتبة |
| `ConnectionLatencyMeter` | متوسط زمن متحرك | excellent/fast/slow/degraded |
| `NotificationDigestComposer` | ملخص مكتومات | حد 5 + سطر محذوفات |
| `ChatComposerModel` | مسودة إرسال | 4000 حرف/4 مرفقات/حجوم |
| `CompanionOnboardingModel` | 5 خطوات إعداد | أول خطوة غير مكتملة |
| `SyncWindowCalendar` | نوافذ يومية | داخل/خارج + دقائق الانتظار |
| `VoiceTranscriptionQueue` | طابور نسخ محلي | PENDING/DONE/FAILED |
| `AttachmentThumbnailPlanner` | أبعاد مصغرات | نسبة محفوظة |
| `CompanionPrivacyRedactor` | إخفاء حساسات للمعاينة | هاتف/بريد/بطاقة/آيبان/مفاتيح/رموز |
| `CompanionSyncWorkerContract` | مراحل العامل الخلفي | CHECK_POLICY أولًا دائمًا |
| `ScreenStateGate` | تفاعلات الشاشة | مقفول/نشط/مطفأ |
| `VoiceAutoSendPolicy` | إرسال صوت آلي | بلا إرسال إلا بموافقة صريحة |
| `UploadPreflightChecker` | فحص قبل الرفع | سبب عربي لكل رفض |
| `NetworkTypePolicy` | قرار الشبكة | chunk واي فاي 4MB / بيانات 512KB |

## د. تنبيهات التكامل

1. `ChatComposerModel` يعتمد `ChatSessionStore.MAX_TEXT_CHARS` — إن غيّرت
   حد الخادم `MAX_TEXT`، غيّر الاثنين واختبار العقد يفشل إن انفصلا.
2. `UploadPreflightChecker` يعيد حساب base64 بنفس معادلة
   `UploadPayloadBuilder` — عدّل الاثنين معًا عند تغيير الحدود.
3. `CompanionDeviceRegistry.DEFAULT_SCOPES` يجب أن يطابق
   `DEFAULT_DEVICE_SCOPES` في loky_link.py — النسخ المتعمدة؛ اختبار
   العقد المزدوج (عند توسيعه للنطاقات) يفشل عند الانحراف.
4. `CompanionQuota` لا يفرض نفسه على المسارات تلقائيًا — ربطه بمسار
   `/v1/attachments` خطوة تالية موثقة (يستدعى check قبل معالجة الحمولة).

---
*الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).*
