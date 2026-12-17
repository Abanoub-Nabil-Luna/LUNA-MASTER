# مرجع نقاط النهاية المحلية لرفيق VEIO (نظام #21 — communication_manager)

هذا المرجع يصف نقاط النهاية المحلية التي يستدعيها تطبيق رفيق Android كما
تنفَّذ في هذا الفرع، مع حدود الأمان والخصوصية لكل نقطة. المصدر الحقيقي للعقد
هو الكود: `modules/core/integrations/loky_link.py` (الخادم) و`loky_link_security.py`
(التوقيع والنطاقات)، ومن جانب العميل `VeioApiClient.kt` وأخواتها.

**حدود عامة غير قابلة للتفاوض:**
- الخادم يرتبط بالحلقة المحلية افتراضيًا (loopback)؛ أي وصول من الهاتف يتطلب
  TLS أو تفعيلًا تطويريًا صريحًا لشبكة LAN الخاصة (RFC1918) أو Tailscale.
- المصادقة: رمز جهاز صادر عند الاقتران، والأجهزة الجديدة توقع كل طلب بـ
  HMAC-SHA256 بخمسة ترويسات `X-VEIO-*` (نافذة ±120 ثانية، نونس فريد، تسلسل
  رتيب صارم لكل جهاز، وهاش SHA-256 للجسم داخل النص القانوني).
- الصلاحيات نطاقات يمنحها المالك للجهاز؛ ما ليس افتراضيًا لا يعمل إلا بعد
  منحه صراحة، وكل مسار غير ممنوح يفشل بـ 403، وكل معالج غير مسجل بـ 503.

| النقطة | الطريقة | النطاق المطلوب | الافتراضي؟ | حد الجسم |
|---|---|---|---|---|
| `/v1/pair` | POST | (اقتران برمز قصير العمر) | — | صغير |
| `/v1/permissions` | GET | chat (مصادقة) | نعم | — |
| `/v1/chat` | POST | `chat` | نعم | 12MB (صور/PDF) |
| `/v1/voice` | POST | `voice:send` | لا | 6MB (صوت) |
| `/v1/notifications` | GET | `notifications:read` | لا | — |
| `/v1/history` | GET | `history` | نعم | — |
| `/v1/memory/read` | POST | `memory:read` | نعم | 64KB |
| `/v1/memory/write` | POST | `memory:write` | نعم | 64KB |
| `/v1/memory/delete` | POST | `memory:write` | نعم | 64KB |
| `/v1/pc/status` | GET | `pc:control` أو فرعية | لا | — |
| `/v1/pc` | POST | حسب الأمر الفرعي | لا | 12MB |
| `/v1/study/sync` | GET/POST | `study:sync` | لا | 24MB |
| `/v1/unpair` | POST | (مصادقة) | — | — |

## تفاوتات مهمة لكل نقطة

### POST /v1/chat — شات بنص ومرفقات
- الطلب: `{"text": "...", "mode": "chat", "images": [{"mime": "...", "data": "<base64>"}]}`.
- قائمة بيضاء الميمات: `image/jpeg`, `image/png`, `image/webp`, `application/pdf`.
- الحدود: 4 مرفقات كحد أقصى؛ 4MB بعد base64 للصورة، 9MB لـ PDF. العميل يقلص
  الصور قبل الإرسال ويلتزم بـ 7MB للـ PDF قبل الترميز.
- التخزين: لا يُخزَّن أي مرفق؛ يمر إلى LUNA داخل معالجة الطلب فقط.

### POST /v1/voice — رسائل صوتية
- الطلب: `{"voice": {"mime": "audio/ogg", "data": "<base64>", "duration_ms": 1200}}`.
- قائمة بيضاء: `audio/ogg`, `audio/mp4`, `audio/mpeg`, `audio/webm`؛ حد base64 4MB
  ومدة حتى 10 دقائق.
- المعالج: معالج التطبيق إن وُجد، وإلا المعالج الافتراضي الجديد الذي يحفظ
  عبر `loky_link_storage.LinkAttachmentStore` (أسماء ملفات مولدة داخليًا،
  مجلد لكل جهاز، كتابة ذرية، فهرس JSON Lines). معرف الجهاز الموثوق من
  المصادقة يعلو على أي قيمة في الحمولة.

### GET /v1/notifications — سحب الإشعارات المحلية
- استجابة: `{"items": [{"id", "title", "body", "created_at", "read"}]}`.
- `limit` بين 1 و100 (افتراضي 50)؛ القص على الخادم والمحلل معًا.
- المعالج `notifications_recent` مسجل عند التطبيق وإلا 503 fail-closed.

## توقيع الطلب (الأجهزة الجديدة إلزاميًا)
النص القانوني بستة أسطر: `METHOD\nPATH\nTIMESTAMP\nNONCE\nSEQUENCE\nSHA256(BODY)`
— المسار بلا query، والتوقيع سداسي صغير لـ HMAC-SHA256 بمفتاح UTF-8.
تنفيذ العميل: `RequestSigning.kt` (متجهات RFC 4231/NIST في اختباراته).

## الصدق
هذا المرجع مكتوب من قراءة الكود الفعلي على هذا الفرع، ولم تُشغَّل الاختبارات
آليًا (CI محجوب بفوترة الحساب). التحقق المحلي:
`python -m pytest tests/test_loky_link_voice.py tests/test_loky_link_storage.py tests/test_loky_link_notifications.py -q`
و`./gradlew :app:testDebugUnitTest`.
