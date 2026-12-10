# تقرير تنفيذ LOKY-119 — فهم الكلام المتداخل (10 ديسمبر 2026)

أصعب بند في المستوى A من [سجل اعتماد المصادر المفتوحة](../research/TIER_A_OPEN_SOURCE_ADOPTION_2026-12-10_AR.md) (PR #133).

## النطاق

- محرك مستقل: `modules/voice/loky_overlapping_speech.py` — **بلا أي تعديل على `main.py`**.
- اختبارات: `tests/test_loky119_overlapping_speech.py` — 13 اختبارًا بلا شبكة ولا حزم ثقيلة (الحقن بدل التثبيت).
- اعتماديات اختيارية موثقة في `requirements-optional.txt`: pyannote-audio (MIT) و whisperX (BSD-2-Clause).

## ما منفذ فعلًا

- فصل المتحدثين بنموذج pyannote محلي فقط (`LOKY_PYANNOTE_MODEL`) — تحميل مؤجل.
- ASR بطوابع زمنية عبر whisperX كخطة بديلة (`LOKY_WHISPERX_MODEL`، عربي افتراضيًا).
- حساب نطاقات التداخل بين متحدثين مختلفين + دمجها — منطق Python خالص مُختبَر رياضيًا.
- فحص سلامة WAV ومعلومات التسجيل عبر مكتبة `wave` القياسية.
- حالات صادقة دائمًا: `error_missing_file` / `error_invalid_wav` / `unavailable_needs_setup` مع دليل إعداد كامل — لا نتائج وهمية.
- ملخص عربي: عدد المتحدثين، المقاطع، نطاقات التداخل، إجمالي زمنها.

## ما ليس منفذًا (حدود صادقة)

- **لم تُشغَّل الاختبارات بعد** — تتطلب بيئة Python على جهاز Windows:
  `python -m pytest tests/test_loky119_overlapping_speech.py -v`
- نماذج pyannote تحتاج موافقة ترخيص وتنزيلًا يدويًا من HuggingFace مرة واحدة؛ بعدها العمل offline تمامًا.
- لا ربط بعد بمجرى الصوت في `main.py` (خطوة تالية تحتاج قرار المالك).
- مصفوفة التتبع سترتقي تلقائيًا إلى `partial` بعد الدمج (أدلة كود + اختبارات)؛ `needs_device_test` بعد تشغيل الاختبارات فعلًا، و`verified` بعد اختبار مايك حقيقي على Windows.

## الرخص

- pyannote-audio — MIT: `THIRD_PARTY_LICENSES/pyannote-audio-MIT.txt`
- whisperX — BSD-2-Clause: `THIRD_PARTY_LICENSES/whisperX-BSD-2-Clause.txt`
- الاختيارية بالكامل: التطبيق يعمل 100% بدونها، ومصدر كل نص رخصة هو ريبو المشروع نفسه.