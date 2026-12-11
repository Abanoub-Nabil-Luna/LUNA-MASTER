# تبنّي بدائل مفتوحة المصدر لعناصر needs_setup — 2026-12-11

**الفرع:** `docs/oss-adoption-needs-setup-20261211` — مراجعة: المصفوفة المحدثة (spec_only = 0، تبقى 12 عنصرًا في `needs_setup`).

## القاعدة (كما اتفقنا)

- **تضمين دائم:** رخص MIT / Apache-2.0 / BSD فقط.
- **مرجع قراءة فقط:** GPL / AGPL / MPL وغيرها — نتعلم منها ولا ننسخ كودًا.
- صفر خدمات مدفوعة، وكل عنصر لا يُشغَّل إلا بموافقة واختبار المالك على الجهاز.
- مستبعد سلفًا بقرارات موثقة: Kopia، OPA، AnythingLLM، Node-RED، YARA، Semgrep، podcastfy.

## الخريطة: العنصر → البديل المُتحقَّق من رخصته

| العنصر | البديل الموصى به | الرخصة (تم التحقق من ملف الرخصة نفسه) | الحكم |
|---|---|---|---|
| LOKY-085 وضع القيادة الصوتية | [faster-whisper](https://github.com/SYSTRAN/faster-whisper) للتعرف على الكلام + [openWakeWord](https://github.com/dscripka/openWakeWord) لكلمة الاستيقاظ | MIT / Apache-2.0 | ✅ تضمين |
| LOKY-085 بديل خفيف للتعرف | [Vosk](https://github.com/alphacep/vosk-api) (تعرف offline صغير) | Apache-2.0 | ✅ تضمين |
| LOKY-122 الإخراج الصوتي السينمائي | [Piper TTS](https://github.com/rhasspy/piper) (ملاحظة: المستودع أُرشف؛ النماذج MIT أيضًا) | MIT | ✅ تضمين (مع مراقبة البديل النشط) |
| LOKY-118/126 استوديو الصوت والمؤثرات | [pydub](https://github.com/jiaaro/pydub) للمعالجة + [audiomentations](https://github.com/iver56/audiomentations) للتأثيرات | MIT / MIT | ✅ تضمين |
| LOKY-126 مرجع معالجة أعمق | [pedalboard](https://github.com/spotify/pedalboard) | **GPL-3.0** | ⚠️ مرجع فقط |
| CAP-speaker_recognition تمييز المتحدثين | [pyannote-audio](https://github.com/pyannote/pyannote-audio) (مطلوب قبول النماذج من HuggingFace) | MIT | ✅ تضمين (يحتاج إعداد) |
| CAP-background_voice التحدث دون فتح الواجهة | openWakeWord + Vosk (نفس رزمة 085) | Apache-2.0 | ✅ تضمين |
| CAP-meeting_notes ملاحظات الاجتماعات | faster-whisper + pyannote (نسخ + تمييز متحدثين) | MIT | ✅ تضمين (بموافقة المشاركين) |
| LOKY-087 فهم الأخطاء من الصور (OCR) | [RapidOCR](https://github.com/RapidAI/RapidOCR) | Apache-2.0 | ✅ تضمين |
| LOKY-011 فهم البيئة ثلاثي الأبعاد بالكاميرا | [Depth-Anything-V2](https://github.com/DepthAnything/Depth-Anything-V2) | Apache-2.0 | ✅ تضمين (نموذج كبير: على GPU فقط) |
| CAP-model_finetuning تهيئة النماذج | [LLaMA-Factory](https://github.com/hiyouga/LLaMA-Factory) (بديل: Axolotl بنفس الرخصة) | Apache-2.0 | ✅ تضمين |
| LOKY-105 التفاعل بالإشارات والصوت | MediaPipe (متبنٍّ مسبقًا في #136 لـ LOKY-046) | Apache-2.0 | ✅ متبنٍّ بالفعل |
| LOKY-066 التفاعل مع عناصر الشاشة | — | — | ❌ مكرر لنظام التحكم الشغال (قرار موثق #137) |
| CAP-spatial_hologram عرض هولوجرام/AR | لا بديل MIT/Apache ناضج للويندوز | — | ⏳ قرار مالك (يتطلب مكدس AR كامل) |

## ملفات الرخص المرفقة

`THIRD_PARTY_LICENSES/` يحتوي الآن نصوص رخص المرشحين المتبنين (10 ملفات، كلها MIT/Apache-2.0)، منقولة حرفيًا من مستودعاتها.

## خطوات التفعيل (لكل عنصر، بترتيب المالك)

1. اختيار المرشح من الجدول وإضافة الاعتمادية إلى `requirements-optional.txt`.
2. غلاف رفيع في `modules/` يستدعي المكتبة (نفس نمط #135/#136).
3. اختبارات offline للمغلف (بنماذج وهمية)، ثم اختبار حقيقي على الجهاز عند المالك.
4. تحديث المصفوفة — العنصر ينتقل من `needs_setup` إلى `implemented_needs_device_test` ثم `verified` بعد تشغيل موثق.

## سياسة الصدق

هذا التقرير يثبت صلاحية الرخص فقط. لا مكتبة تُعد "ميزة منفذة" حتى يُدمج غلافها وتُختبَر على الجهاز الحقيقي.
