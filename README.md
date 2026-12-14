# VEIO — مساعد ذكاء اصطناعي شخصي لسطح المكتب

**VEIO (فيو)** هو تطبيق سطح المكتب للمساعد الذكي، وشخصية المساعد داخله اسمها **LUNA (لونا)**. التطبيق مبني بـ Python وPySide6، ويضم محادثة نصية وصوتية، ومركز دراسة، واستوديو وسائط، وتحكمًا آمنًا بالكمبيوتر، وذاكرة منظمة — مع سياسة صدق صارمة: لا تُعد أي ميزة «جاهزة» إلا بأدلة تنفيذ واختبار.

## هوية المنتج

- اسم التطبيق والمنتج: **VEIO (فيو)**.
- اسم شخصية المساعد: **LUNA (لونا)**.
- اسم ملف Windows التنفيذي: `VEIO.exe`.
- حزمة Windows: `VEIO-Windows-x64.zip`.

## الحالة الحالية

| المؤشر | القيمة |
|---|---|
| الإصدار | 0.2.0 (انظر `VERSION_INFO_AR.txt` و[CHANGELOG.md](CHANGELOG.md)) |
| الاختبارات | آخر تشغيل موثق على Linux (2026-12-12، بعد إصلاحات vosk/LOKY-046/المصفوفة): 2,962 ناجحًا · 53 متخطى · 0 فاشل — اختبارات طبقة Windows الأصلية والأصول المولّدة (LUNA.glb) تُخطى تلقائيًا خارج بيئتها، و3 ملفات اختبار GUI تحتاج مكتبات Qt النظام في البيئات المصغرة، وRuff نظيف، وعقود JS للأفاتار 296/296 — راجع [تقرير المرحلة الأولى](docs/reports/PHASE_1_FOUNDATION_AUDIT_2026-12-12_AR.md). CI على `main` محجوب برسالة فوترة GitHub (Billing & spending limit)؛ لا تُعتمد إصدارًا قبل تشغيل CI فعلي كامل |
| حزمة Windows | Workflow البناء والتغليف مُعدّ لكل PR؛ حاليًا لا تصل Jobs إلى أول خطوة بسبب تعطل تخصيص Runner، لذلك لا يوجد artifact حديث مؤكد |
| المصفوفة | [docs/reports/FEATURE_TRACEABILITY_MATRIX_AR.json](docs/reports/FEATURE_TRACEABILITY_MATRIX_AR.json) — 238 سجلًا بأدلة (236 تحتاج اختبار جهاز، و2 تحتاج إعدادًا) |
| تدقيق الأنظمة الستين | [data/catalogs/LOKY_SYSTEMS_60_AUDIT_AR.json](data/catalogs/LOKY_SYSTEMS_60_AUDIT_AR.json) — 60 نظامًا: 28 لها أدلة كود واختبارات، 23 partial، و3 تحتاج اختبار جهاز، و32 مواصفة فقط، و2 تحتاج إعدادًا؛ 3 موصولة تشغيليًا و0 verified بالكامل |

## البدء السريع (Windows)

1. نزّل حزمة Windows من artifact آخر تشغيل CI ناجح، أو شغّل من المصدر.
2. انسخ `.env.example` إلى `.env` وأضف مفتاح مزود واحد على الأقل (Groq أو Gemini أو OpenAI). **لا تشارك `.env`.**
3. شغّل `install_all.bat` لتجهيز البيئة الافتراضية وتثبيت المتطلبات الأساسية الخفيفة فقط.
4. شغّل `run_veio.bat`.

الإضافات مثل `PySide6-WebEngine` (عارض الأفاتار ثلاثي الأبعاد)، و`FSRS` (الجدولة التكيفية للمذاكرة)، وEdge-TTS وWhisperX وPlaywright وPyannote ومحركات الذاكرة المحلية لا تُثبت افتراضيًا. اعرضها باستخدام مفسر البيئة الافتراضية: `.venv\Scripts\python.exe tools\install_requirements.py --list-optional`، وثبّت ما تحتاجه فقط باستخدام `.venv\Scripts\python.exe tools\install_requirements.py --optional-package NAME`. يمكن تثبيت كل الإضافات صراحةً باستخدام `--with-optional`، لكن ذلك قد يكون ثقيلًا ويحتاج مساحة وذاكرة أكبر.

لتشغيل الحزمة الجاهزة راجع [packaging/windows/README_FIRST_AR.txt](packaging/windows/README_FIRST_AR.txt).

### إضافات اختيارية للمستندات

المسار الافتراضي لقراءة PDF يظل خفيفًا (pypdf مع OCR المحلي عند الإعداد). لتحليل تخطيط الصفحات والجداول عبر Docling:
1. ثبّت الحزمة المنفصلة داخل بيئة VEIO: `.venv\Scripts\python.exe -m pip install -r requirements-docling.txt`.
2. جهّز نماذج Docling محليًا بنفسك وراجع تراخيص ملفات النماذج؛ VEIO لا ينزّلها.
3. اضبط `VEIO_DOCUMENT_BACKEND=docling` و`DOCLING_ARTIFACTS_PATH` و`HF_HUB_OFFLINE=1` و`TRANSFORMERS_OFFLINE=1` قبل تشغيل التطبيق.

هذه الإضافة غير موجودة في التثبيت أو حزمة Windows الافتراضيين، ولا تتصل بخدمات OCR بعيدة. راجع [سجل تفعيل القدرات](docs/research/CAPABILITY_ACTIVATION_STATUS_AR.md) للتفاصيل.

## بناء حزمة Windows من المصدر (للمطور)

بعد تشغيل `install_all.bat`، تأكد من وجود Node.js 22 أو أحدث، ثم شغّل:

```bat
build_veio.bat
```

يبني هذا الأمر عارض VRM المحلي وTalkingHead/MotionEngine، ثم ينشئ حزمة PyInstaller، ويتحقق من ملفات التشغيل والمهارات والأصول وجميع إشعارات تراخيص المكونات الخارجية، وينفذ فحص إقلاع معزولًا على الحزمة، ثم يختبر استخراج ZIP ويولد `VEIO-Windows-x64.zip.sha256` بجانب الحزمة. يلزم Node.js 22+ واتصال إنترنت أو npm cache مكتمل لتثبيت حزم البناء، وقد يحتاج أول بناء إلى تنزيل النموذج المثبّت. إن لم تثبّت `PySide6-WebEngine` اختياريًا، سيعمل التطبيق بأفاتار Qt الخفيف بدل عارض 3D؛ لتضمين عارض 3D ثبّت أولًا `.venv\Scripts\python.exe tools\install_requirements.py --optional-package pyside6-webengine`. لا تعتبر الحزمة جاهزة قبل نجاح التحقق، وجرّب `Start_VEIO.bat` بعد فكها.

## ماذا يقدم VEIO؟

تشمل المناطق الرئيسية محادثة عربية بشخصية LUNA، ومركز دراسة (بطاقات/امتحانات/Cornell/استشهاد صفحات/تقييم مستوى)، وصوتًا (تسجيلًا وتشغيلًا وتفريغًا اختياريًا)، وصورًا عبر مزود خارجي بمفتاح، وبحث ويب بميزانية طلبات، وتحكمًا بالكمبيوتر مع جلسات مسجلة، وذاكرة حوارية ويومية. أضيف فهرس معرفة محلي SQLite/FTS5، وتحليل CSV محلي بعد موافقة الخصوصية، وقراءات صحة الجهاز وواجهات الشبكة، وخيار PDF متقدم عبر Docling لا يعمل إلا بنماذج محلية ووضع offline، وتجهيز مساحة Windows Sandbox منقّاة دون تشغيل تلقائي، ومساحات Git Worktrees معزولة لوكلاء البرمجة (إنشاء/عرض/إزالة بموافقة؛ من دون تنفيذ تلقائي أو دمج). راجع [مصفوفة تتبع القدرات](docs/reports/FEATURE_TRACEABILITY_MATRIX_AR.json) وسجل الأنظمة الستين للأدلة والحالة.

## التوثيق

- [مركز الإضافات وإدارة المهارات وخوادم MCP](docs/foundation/EXTENSIONS_CENTER_AR.md)

- **دليل المستخدم:** [docs/guides/](docs/guides/) — البدء، مركز الدراسة، أدوات الوسائط والدراسة، ذكاء الويب.
- **دليل المطور:** [docs/guides/DEV_GUIDE_AR.md](docs/guides/DEV_GUIDE_AR.md)
- **فهرس التوثيق:** [docs/README.md](docs/README.md)
- **لوحة الفريق ومعايير الإنجاز:** [docs/team/DEV_BOARD_AR.md](docs/team/DEV_BOARD_AR.md)
- **فهرس أبحاث GitHub والاستيراد:** [docs/research/README.md](docs/research/README.md) — يميز بين ما حُفظ كمرجع وما أُعيد تكييفه داخل VEIO.
- **مكتبة المصدر الخارجي وتراخيصه:** [third_party/README.md](third_party/README.md) و`THIRD_PARTY_LICENSES/`.

## الأمان والخصوصية

- المفاتيح في `.env` محليًا فقط — لا تُرفع أبدًا إلى Git.
- `runtime_connected` و`verified` في سجل الأنظمة لا يتحولان إلى `true` إلا بعد ربط تشغيلي موثق واختبار حقيقي.
- العمليات الحساسة تمر عبر بوابة الأمان مع سجل تدقيق.
- أدوات الشبكة والمتصفح تفحص مدخلاتها بحثًا عن مفاتيح API وبيانات اعتماد معروفة قبل عرض الموافقة؛ هذا حاجز heuristic وليس نظام DLP كاملًا.
- Windows Sandbox يُجهّز يدويًا بمدخل للقراءة فقط ومخرج منفصل، مع تعطيل الشبكة والحافظة؛ VEIO لا يشغّله تلقائيًا.

## المصدر الخارجي والتراخيص

المراجع المنقولة محفوظة منفصلة عن كود التشغيل داخل `third_party/` و`docs/research/imported/`. لا يعني وجود نسخة مصدرية خارجية أنها مفعلة في VEIO. راجع فهارس المصدر والتراخيص قبل إعادة الاستخدام.

## الترخيص

مشروع خاص — جميع الحقوق محفوظة لصاحب المشروع، مع بقاء تراخيص وإشعارات كل مكوّن خارجي كما هي.
