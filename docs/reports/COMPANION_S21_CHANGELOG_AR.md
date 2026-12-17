# سجل تغييرات نظام #21 — فرع feat/companion-attachments-s21

> ملخص ما أضافه هذا الفرع مقارنة بـmain، وحدةً بوحدة. المصدر: الكود نفسه.
> الصدق: الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب)؛
> لم يُبنَ APK ولم يُشغَّل جهاز.

## الخادم (Python — بلا تبعيات خارجية)

| الوحدة/التعديل | نوعه | أبرز ما فيه |
|---|---|---|
| `loky_link.py` | توسعة | مسار POST /v1/attachments (نطاق attachments:send غير افتراضي) + معالج attachments_save افتراضي + معالج notifications_recent افتراضي + MAX_BODY_ATTACHMENTS=20MB |
| `loky_link_uploads.py` | جديد | تخزين مرفقات: قائمة بيضاء MIME + توقيع سحري + أسماء uuid + حدود خام/base64 |
| `tests/test_loky_link_uploads.py` | اختبار | كل الضمانات أعلاه |
| `tests/test_loky_link_attachments.py` | اختبار | مراسٍ loky_link.py للمسار الجديد |
| `loky_companion_notifications.py` | جديد | سجل إشعارات الرفيق (500 حد، تنقية قبل الكتابة، ذرية) |
| `tests/test_loky_companion_notifications.py` | اختبار | — |
| `tests/test_loky_link_notifications_default.py` | اختبار | مرسى المعالج الافتراضي |
| `loky_link_chat_history.py` | جديد | محفوظات شات (4000 حرف، دوران ذري) |
| `tests/test_loky_link_chat_history.py` | اختبار | — |
| `loky_link_audit.py` | جديد | سجل تدقيق (أنواع مغلقة + تنقية حتمية) |
| `tests/test_loky_link_audit.py` | اختبار | — |
| `loky_link_battery.py` | جديد | تصنيف بطارية (عتبات 25/10 مطابقة للعميل) |
| `tests/test_loky_link_battery.py` | اختبار | — |
| `loky_link_prune.py` | جديد | تقليم + ضغط فهارس بلا فقدان حقول |
| `tests/test_loky_link_prune.py` | اختبار | — |
| `loky_link_backups.py` | جديد | نسخ/استعادة نصية آمنة (20 نسخة دورية) |
| `tests/test_loky_link_backups.py` | اختبار | — |
| `loky_link_pulse.py` | جديد | حمولة نبضة الحالة بلا محتوى مستخدم + كاش 2 ثانية |
| `tests/test_loky_link_pulse.py` | اختبار | — |
| `loky_link_metrics.py` | جديد | عدادات يومية مجهولة (مفاتيح مغلقة، 90 يوم) |
| `tests/test_loky_link_metrics.py` | اختبار | — |
| `loky_link_quota.py` | جديد | حصص يومية (قرار منفصل عن السحب، فشل مغلق) |
| `tests/test_loky_link_quota.py` | اختبار | — |
| `loky_link_device_registry.py` | جديد | سجل أجهزة/نطاقات (منح/سحب/إبطال/عرض آمن) |
| `tests/test_loky_link_device_registry.py` | اختبار | — |
| `loky_link_housekeeping.py` | جديد | صيانة موحدة بفشل جزئي آمن |
| `tests/test_loky_link_housekeeping.py` | اختبار | — |
| `loky_link_integrity.py` | جديد | فحص سلامة الفهارس (قراءة فقط) |
| `tests/test_loky_link_integrity.py` | اختبار | — |

## العميل (Kotlin — كل الصفوف JVM-pure بلا Android SDK)

| الصف/الاختبار | نوعه | أبرز ما فيه |
|---|---|---|
| `ConnectionHealthMonitor` | جديد | قاطع دارة (10 فشل/30 ث، نصف نجاح للفتح) |
| `SyncScheduler` | جديد | فترات تكيفية + تراجع أسي |
| `RetryBudget` / `NotificationDeduplicator` | جديد | دلو رموز مشترك / بصمات LRU بنافذة |
| `AttachmentCompressionPlanner` | جديد | خطط SEND_AS_IS/RECOMPRESS/REJECT |
| `VoiceLevelGate` / `VoiceDraftManager` | جديد | بوابات صوت + حدود 10د/4MB مطابقة للخادم |
| `CompanionSettingsModel` / `DeviceEventsJournal` | جديد | إعدادات + جورنال منقًى |
| `UploadPayloadBuilder` / `UploadQueuePersistence` | جديد | عقد الحمولة + طابور ينجو من الإغلاق |
| `LocalEndpointCatalog` / `ConnectionProfile` | جديد | 9 مسارات + قواعد قبول مضيف |
| `BackgroundSyncPolicy` / `PushNotificationGate` / `BatteryAwareThrottle` | جديد | قرار Skip مغلق / بوابة fail-closed / تقسيم بالبطارية |
| `ChatSessionStore` | جديد | 4000 حرف + دوران 200 |
| `AttachmentUploadPipeline` / `MediaGalleryModel` | جديد | تخطيط دفعة + معرض |
| `SignedRequestPolicy` / `NotificationPreferences` | جديد | نص قانوني مطابق + تفضيلات لكل مصدر |
| `PairingCodeEntry` / `DataUsageMeter` | جديد | إدخال 6 خانات + عدادات |
| `ServerContractTest` | اختبار | عقد مزدوج كتالوج↔خادم |
| `CompanionDiagnosticsModel` | جديد | تقرير تشخيص نصي |
| `ConnectionLatencyMeter` / `NotificationDigestComposer` | جديد | متوسط متحرك / ملخص مكتومات |
| `ChatComposerModel` / `CompanionOnboardingModel` | جديد | مُرسِّل / 5 خطوات إعداد |
| `SyncWindowCalendar` / `VoiceTranscriptionQueue` | جديد | نوافذ يومية / طابور نسخ محلي |
| `AttachmentThumbnailPlanner` / `CompanionPrivacyRedactor` | جديد | مصغرات / إخفاء حساسات |
| `CompanionSyncWorkerContract` / `ScreenStateGate` / `VoiceAutoSendPolicy` | جديد | عقد عامل / شاشة / إرسال آلي بصوت |
| `UploadPreflightChecker` / `NetworkTypePolicy` | جديد | فحص قبل الرفع / قرار الشبكة |
| `CompanionEventBus` / `ThrottledJournaller` | جديد | ناقل أحداث / سجل مقيَّد |
| `MessageSearchModel` / `AttachmentCaptionModel` | جديد | بحث عربي مطبع / تسميات بحماية أسرار |
| `QuickReplyModel` / `CompanionBackupPlanner` | جديد | ردود سريعة / نسخ محلي مخطط |

## التوثيق (docs/reports/)

COMPANION_S21_DESIGN_AR.md، COMPANION_S21_TESTING_GUIDE_AR.md،
COMPANION_S21_SECURITY_NOTES_AR.md، COMPANION_S21_DEVICE_RUNBOOK_AR.md،
COMPANION_S21_API_ADDITIONS_AR.md، COMPANION_S21_RISK_REGISTER_AR.md،
COMPANION_S21_CHANGELOG_AR.md — ووثائق مرجعية سابقة على الفرع.

## ما لم يفعله هذا الفرع عمدًا

- أي سطر Android SDK (أذونات/WorkManager/Notifications/كاميرا) — قائمة
  القبول الجهازي هي حقيقة النظام (`COMPANION_DEVICE_ACCEPTANCE_CHECKLIST_AR.md`).
- ربط CompanionQuota بمسارات الخادم (موثق كخطوة تالية).
- اختبار HTTP بمقابس حقيقية.
- بناء APK أو تشغيل أي اختبار آليًا.
