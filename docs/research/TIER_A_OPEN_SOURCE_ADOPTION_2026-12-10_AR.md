# اعتماد المستوى A من المصادر المفتوحة — 115 مواصفة (10 ديسمبر 2026)

> نتيجة بحث موسع في GitHub لسجلات `specification_only` الـ 115 في مصفوفة التتبع (نسخة 2026-12-10).
> هذا القرار اعتماد (adoption record) بنفس أسلوب [GITHUB_COMPONENTS_ADOPTED.md](GITHUB_COMPONENTS_ADOPTED.md):
> يحدد المصدر والرخصة وحدود الدمج، **ولا يتضمن أي تغيير كود**. لا يتحول أي سجل إلى
> `implemented_needs_device_test` إلا بعد كود واختبارات، ولا إلى `verified` إلا بتشغيل حقيقي على Windows.
> صفر خدمات مدفوعة. التراخيص محفوظة نصيًا في `THIRD_PARTY_LICENSES/`.

## منهجية الاختيار

- المصدر: مصفوفة التتبع المولدة آليًا (237 سجلًا)، فلترة `status == specification_only` (115 سجلًا).
- فحص المرشحين بالنجوم وتاريخ آخر push والرخصة الفعلية من ريبو كل مشروع نفسه.
- المعايير: رخصة MIT/Apache/BSD للدمج، توافق مع سياسة الأوفلاين-أولاً، إمكانية التحميل المؤجل (lazy) كاعتمادية اختيارية، ومرور عبر بوابة الأمان.
- استُبعدت: n8n (رخصة fair-code)، Anki وKhoj وClamAV (GPL/AGPL — مرجع فقط)، ومشاريع بلا صيانة أو بلا رخصة واضحة.

## قرارات الاعتماد

### 1) LOKY-151 — LOKY Browser Agent → browser-use

- Repository: https://github.com/browser-use/browser-use
- License: MIT — النص: THIRD_PARTY_LICENSES/browser-use-MIT.txt
- الحالة وقت الاعتماد: 123,195 نجمة، آخر push يوم 2026-12-09.
- الحدود: **الدمج قائم فعلاً** — تقرير التشغيل الحقيقي 2026-12-08 يوثق سلسلة كاملة ناجحة (بوابة الأمان → Chromium headless → وكيل → Groq → CDP → استخراج JSON سليم).
- ملاحظة أمانة: المصفوفة تسجل LOKY-151 كـ `specification_only` بينما التقرير الميداني يؤكد تشغيلًا ناجحًا. المطلوب: إعادة ربط أدلة المصفوفة بهذا التنفيذ ثم إعادة توليدها.

### 2) LOKY-158 — LOKY Universal MCP Ecosystem → MCP Python SDK

- Repository: https://github.com/modelcontextprotocol/python-sdk
- License: MIT — النص: THIRD_PARTY_LICENSES/MCP-python-sdk-MIT.txt
- الحالة: 25,118 نجمة، الـ SDK الرسمي للبروتوكول، آخر push يوم 2026-12-01.
- الحدود: اعتمادية اختيارية تُضاف إلى `requirements-plugin-runtime.txt` (الموجود أصلًا)، تحميل مؤجل من طبقة الإضافات. الدور: عميل MCP يربط خوادم المهارات القائمة، لا خادم.
- لا يُفعّل أي خادم خارجي افتراضيًا؛ كل اتصال يمر عبر موافقات الإضافات الحالية.

### 3) LOKY-119 — فهم الكلام المتداخل → pyannote-audio (+ WhisperX كمحرك ASR)

- Repository: https://github.com/pyannote/pyannote-audio — License: MIT — النص: THIRD_PARTY_LICENSES/pyannote-audio-MIT.txt
- Repository: https://github.com/m-bain/whisperX — License: BSD-2-Clause — النص: THIRD_PARTY_LICENSES/whisperX-BSD-2-Clause.txt
- الحالة: 10,890 و 26,647 نجمة، مرجع الـ diarization والـ word-timestamps عالميًا.
- الحدود: اعتمادية اختيارية ثقيلة (تسحب PyTorch) — تُضاف إلى `requirements-optional.txt`/مسار الصوت وتُحمَّل مؤجلًا فقط عند طلب ميزة الفصل المتعدد المتحدثين؛ التطبيق يعمل كاملًا بدونها.
- قيود موثقة: نماذج pyannote تُنزَّل مرة واحدة وتُخزن محليًا (وضع offline بعدها)، وبعضها يحتاج موافقة ترخيص من HuggingFace — تُجهَّز يدويًا مثل سابقة Docling، ولا يُعد اسم الميزة جاهزًا إلا بجهاز حقيقي.

### 4) LOKY-046 — التحكم بإيماءات اليد → MediaPipe

- Repository: https://github.com/google-ai-edge/mediapipe
- License: Apache-2.0 — النص: THIRD_PARTY_LICENSES/mediapipe-Apache-2.0.txt
- الحالة: 38,099 نجمة، صيانة Google، آخر push يوم 2026-12-10.
- الحدود: اعتمادية اختيارية في وحدة الرؤية، تحميل مؤجل، تعمل فقط عند إذن الكاميرا الصريح من المستخدم، ولا ترسل أي إطار خارج الجهاز.

### 5) LOKY-052 + LOKY-116 — المترجم الفوري والمعاني متعددة اللغات → Argos Translate

- Repository: https://github.com/argosopentech/argos-translate
- License: MIT — النص: THIRD_PARTY_LICENSES/argos-translate-MIT.txt
- الحالة: 6,723 نجمة، ترجمة عصبية offline بالكامل بلا أي API.
- الحدود: اعتمادية اختيارية، حزم اللغات تُنزَّل يدويًا وتُخزن محليًا؛ مفتاح ترجمة سحابي يظل بديلًا اختياريًا عبر الموجود، لا شرطًا.

### 6) LOKY-134 — التدريس التكيفي → py-fsrs

- Repository: https://github.com/open-spaced-repetition/py-fsrs
- License: MIT — النص: THIRD_PARTY_LICENSES/py-fsrs-MIT.txt
- الحالة: 546 نجمة، الحزمة الرسمية لخوارزمية FSRS المعتمدة في Anki نفسها؛ نقدي النجوم مقبول لأن القيمة في الخوارزمية لا الحجم.
- الحدود: اعتمادية اختيارية صغيرة خالصة من مكتبات ثقيلة؛ تُربط بمجدول بطاقات مركز الدراسة الحقيقي، وتواريخ المراجعة تُخزن في قاعدة الذاكرة المحلية.

### 7) LOKY-066 + LOKY-069 — تفاعل عناصر الشاشة والتحكم المكاني بالنوافذ → pywinauto

- Repository: https://github.com/pywinauto/pywinauto
- License: BSD-3-Clause — النص: THIRD_PARTY_LICENSES/pywinauto-BSD-3-Clause.txt
- الحالة: 6,493 نجمة، أداة أتمتة واجهات Windows القياسية، صيانة نشطة.
- الحدود: اعتمادية اختيارية تكمل طبقة التحكم بالكمبيوتر القائمة (وليست بديلًا عنها)؛ كل استدعاء write/costly يمر عبر مستويات الصلاحية والموافقة الحية الموجودة في حلقة الوكيل.

### 8) LOKY-068 — تسجيل جلسات التحكم ومراجعتها وإعادة تشغيلها → تنفيذ أصلي فوق (7)

- لا اعتمادية خارجية جديدة: طبقة تسجيل أحداث + إعادة تشغيل مبنية فوق pywinauto، بسجل تدقيق موجود أصلًا.
- تسجيل الإحداثيات والعناوين فقط بلا محتوى شاشة افتراضيًا، مع موافقة صريحة قبل إعادة التشغيل.

## ما لم يُعتمد (بسبب رخصة أو جودة)

- n8n (LOKY-067): fair-code وليست مفتوحة المصدر بالمعنى المعتمد — البديل المعتمد: Node-RED (Apache-2.0، 23,967 نجمة) كمرجع تصميم، والبنية الأصلية تُبنى داخل modules/.
- Anki و Khoj (LOKY-134/154): AGPL — مرجع تصميم فقط، لا نسخ كود.
- ClamAV/Wazuh (LOKY-128): GPL/رخصة خاصة — يُكتفى بـ YARA (BSD-3، 10,105 نجمة) لاحقًا في المستوى B.
- مشاريع النماذج اللغوية المستقلة (OpenHands، aider…): خلف نطاق سطح المكتب الحالي وسياسة الأوفلاين — مرجع فقط.

## الآثار المتوقعة على المصفوفة

- لا يتغير أي سجل بهذا الـ PR. بعد دمج كود واختبارات لكل بند: 115 → تنازلي في `specification_only`.
- أولوية التنفيذ المقترحة (الأخف حِملًا أولًا): py-fsrs ← argos-translate ← pywinauto ← python-sdk ← mediapipe ← whisperX/pyannote.

## حدود هذا الاعتماد

- هذا ملف قرارات وتوثيق مصدر ورخص، ولا يضمن عملًا قبل الاختبار الحقيقي.
- الإصدارات المثبتة تُثبَّت وقت دمج كل اعتمادية في requirements وتُوثق هنا.