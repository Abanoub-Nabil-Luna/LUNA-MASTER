# تقرير ترحيل Sherpa Silero VAD الاختياري إلى VEIO

**التاريخ:** 13 ديسمبر 2026  
**النطاق:** مسار إدخال الصوت على Windows Desktop  
**الفرع:** \`veio/sherpa-vad-migration-batch5\`

## ما أُضيف

- \`modules/core/core_voice/loky_sherpa_vad.py\`: محول محلي لـSherpa-ONNX VoiceActivityDetector باستخدام Silero VAD.
- \`requirements-sherpa-vad.txt\`: اعتماد اختياري مستقل \`sherpa-onnx>=1.10,<2\`.
- \`tests/test_loky_sherpa_vad.py\`: اختبارات لعقد الإعداد المحلي، التهيئة، تسجيل مقطع في الذاكرة، الإلغاء، وربط الاختيار الصريح.
- \`modules/core/core_voice/loky_speech.py\`: توصيل backend الاختياري إلى \`record_utterance()\`، وإضافة \`warm_up_vad()\`.

## كيفية تفعيله اختياريًا

ثبّت الحزمة فقط عند الحاجة:

\`\`\`powershell
python -m pip install -r requirements-sherpa-vad.txt
\`\`\`

جهّز ملف Silero VAD ONNX محليًا من مصدر موثوق، ثم اضبط:

\`\`\`powershell
$env:LOKY_VAD_BACKEND = "sherpa-silero"
$env:LOKY_SHERPA_VAD_MODEL_PATH = "C:\\Models\\silero_vad.onnx"
$env:LOKY_SHERPA_VAD_MIN_SILENCE_S = "0.9"
$env:LOKY_SHERPA_VAD_THRESHOLD = "0.5"
\`\`\`

لا يوجد تنزيل تلقائي للملف، ولا نموذج مضمن في المستودع. إذا لم يتم ضبط المتغيرات أو لم تكن الحزمة/الأوزان موجودة، تظهر رسالة إعداد واضحة بدل الرجوع الصامت إلى كاشف مختلف.

## الحفاظ على الموجود

- الافتراضي يظل \`LOKY_VAD_BACKEND=energy\` (أو عدم ضبط المتغير)، فلا يتغير سلوك الميكروفون عند التحديث.
- Whisper وQwenCleo يظلان محركات ASR؛ Sherpa هنا لا يتعرف على الكلام ولا يترجم.
- VoiceTuT يظل محرك TTS المصري؛ لم يتم استبداله بمحرك TTS آخر.
- OpenWakeWord يظل خيار wake-word الموجود؛ هذا التغيير لا يستبدله ولا يضم نموذج wake-word جديدًا.
- التسجيل يستخدم نفس ميكروفون VEIO ويعيد عينات float32 أحادية 16 kHz إلى مسار التفريغ الحالي. لا يحفظ WAV أو ملفات مؤقتة.
- الإعدادات محدودة: زمن الصمت 0.2–2.5 ثانية، العتبة 0.05–0.99، وحد أقصى 25 ثانية للمقطع.

## لماذا لم ننقل Sherpa ASR/TTS كاملة؟

VEIO يملك بالفعل QwenCleo ASR اختياريًا وVoiceTuT TTS اختياريًا. تقرير المرحلة 6 يذكر أن checkpoint VoiceTuT المنشور كبير (نحو 2.47GB) ولم يتم تضمينه أو تنزيله. إضافة ASR/TTS أخرى دون إثبات نموذج عربي محلي أفضل على جهاز 8GB RAM ستزيد الاعتمادات والأوزان دون سد فجوة مؤكدة. الفجوة العملية المستهدفة هنا هي VAD/segmentation فقط.

## المصدر والترخيص

- [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) — Apache-2.0.
- الاستفادة من Python VAD API patterns في \`python-api-examples/vad-microphone.py\` و\`python-api-examples/vad-with-non-streaming-asr.py\`.
- لم يتم نسخ مشروع Sherpa أو تضمين أوزانه؛ الاتصال عبر الحزمة الاختيارية فقط.

## التحقق

لم يتم تشغيل الاختبارات من أداة GitHub؛ يجب تشغيل:

\`\`\`powershell
pytest tests/test_loky_sherpa_vad.py tests/test_speech.py tests/test_continuous_voice_source.py tests/test_wake_word_source.py
ruff check modules/core/core_voice/loky_sherpa_vad.py modules/core/core_voice/loky_speech.py tests/test_loky_sherpa_vad.py
\`\`\`

بعدها يلزم اختبار على Windows بالميكروفون الفعلي وبملف VAD محلي، وقياس RAM/CPU وزمن بداية الكلام ودقة تقسيم نهاية الجملة قبل اعتماد Sherpa كخيار موصى به للمستخدم.
