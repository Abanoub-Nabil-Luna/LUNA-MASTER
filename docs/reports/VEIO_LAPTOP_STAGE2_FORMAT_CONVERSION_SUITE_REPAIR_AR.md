# تقرير المرحلة الثانية — مسار تحويل الصيغ الأصلي وإصلاح خط الأساس (2026-12-13)

هذه المرحلة تُكمل ما تركته المرحلة الأولى (PR ‎#228) وتنفيذ بند `CAP-format_conversion`،
بالإضافة إلى إصلاح كسور دخلت `main` مع دفعات متصفحة (#233) وأدوات Windows (#226/#227).

## 1) قدرة `format_conversion`: من `needs_setup` إلى `ready`

**القرار: MERGE** — مسار أصلي خفيف مملوك لـVEIO على الأساس، وLibreOffice خيار اختياري للصيغ الثقيلة.

| البيان | التفصيل |
|---|---|
| الملف المعدَّل | `modules/core/core_foundation/lok_capabilities.py` (`FormatConverter`) |
| القرار | Merge (مسار أصلي + fallback اختياري) |
| سبب التفوق | المسار القديم كان يعتمد LibreOffice فقط (سبب حالة `needs_setup`)؛ المسار الجديد يستخدم اعتماديات مطلوبة أصلًا: python-docx وopenpyxl وpypdf وPillow وreportlab |
| التعديلات | تحويلات أصلية: csv→xlsx، md/txt→docx، docx→txt، md/txt→pdf (بتشكيل عربي عبر `_shape_arabic` من `loky_media_study_tools`)، صور بين الصيغ المدعومة من Pillow؛ قائمة الصيغ المسموحة (11 صيغة) وعقد النشر الذري `_publish_atomically` بدون overwrite بقي كما هو؛ أي مسار غير مدعوم يرتد إلى LibreOffice إن وُجد وإلا فخطأ صادق |
| الحمايات | كتابة خلايا xlsx كنص (منع حقن الصيغ)، حدود حجم الإدخال مع الارتداد، لا overwrite، باب الموافقات المركزي كما هو |
| الحالة | `data/catalogs/CAPABILITY_STATUS_AR.json`: ready 75 / needs_setup 2 (hologram قرار مالك + camera عتاد) |

اختبارات جديدة في `tests/test_format_converter.py` و`tests/test_loky_evidence_capability_runtime.py`
(تمرين فعلي `_cap_format_conversion`) — كلها تعمل فعليًا على هذا الجهاز.

## 2) إصلاح كسور كانت في `main` قبل هذه المرحلة

هذه الكسور دخلت من دفعات أخرى دُمجت دون تشغيل الاختبارات، وأصلحناها هنا لأنها تمنع
خط الأساس الأخضر:

| الملف | الخلل | الإصلاح | القرار |
|---|---|---|---|
| `tests/test_veio_command_risk.py` | خطأ صياغة (escaping مكسور) يمنع جمع الحزمة كاملة | تبنّينا إصلاح upstream الأحدث (`0e0cdb1` بتفكيك `_split_commands`) وحذفنا إصلاحنا المحلي المكرر | Keep upstream |
| `modules/core/agents/veio_windows_tree.py` | أنماط توكينات خاصة بخلاف حارس المعمارية | `_SECRET_VALUE` يُبنى الآن من `foundation.secrets.TOKEN_PATTERNS` — مصدر واحد | Merge |
| `modules/core/agents/loky_browser_extract.py` | أنماط توكينات خاصة + قيمة `href/src` لم تُنقَّ من سلاسل الاستعلام في مسار بايثون (دفاع ثانٍ بعد JS) | مركزة الأنماط + تمرير قيم `href/src` عبر `_safe_page_url` (يُسقط الاستعلام ويمنع الروابط غير http/https) | Merge |
| `modules/core/integrations/loky_office_com.py` | أنماط توكينات خاصة + صياغة رسالة "لم يتم حفظ الملف" لا تطابق عقد الاختبار | مركزة الأنماط + موحدة الرسالة على "لم يتم حفظه على القرص" مثل مسار Word | Merge |
| `tests/test_windows_uia.py` | عقد قديم قبل `WindowsAccessibilityTree` (شكل الاستجابة، التسمية المحجوبة، `descendants` مقابل `children`) | تكييف الـfakes مع الشجرة الجديدة + إعادة `matches` للاستجابة `ambiguous_title` في `veio_windows_tree` و`loky_windows_uia` (كانت موجودة في العقد القديم لتوضيح الالتباس) | Merge |
| `tests/test_integrations.py` | عقود نصية هشة على تنسيق `main.py` وأدوات المتصفح الجديدة | تطبيع فراغات للعقد الأول + إضافة `browser_extract_article` و`browser_extract_structured_data` إلى مجموعة الأدوات المتوقعة (تحمل العقد كاملًا: permission/risk/confirm) | Merge |
| `tests/test_permission_alignment_batch2.py` | توقع اقتباس مفردة `'luna_virtual_prop'` بينما المصدر يستخدم مزدوجة | تكييف الاقتباس — العقد نفسه | Merge |
| `tests/test_loky_office_com.py` | `\\n` حرفية داخل f-string تمنع مطابقة السطر الحقيقي أبدًا | `\n` حقيقية | Replace (خطأ اختبار) |
| `tests/test_core_domains.py` + `tools/core_domain_map.py` | وحدات #233 الجديدة خارج خرائط النطاقات | إضافة `loky_browser_extract` (agents) و`loky_office_com` (integrations) + shims توافق `modules/core/loky_browser_extract.py` و`modules/core/loky_office_com.py` + override تصنيف | Merge |

## 3) الأرقام

- الملفات المعدَّلة: 19 + ملفان جديدان (shims) + هذا التقرير.
- الاختبارات: **3664 passed / 0 failed / 50 skipped** (كل التخطي موثق — طبقات Windows/عتاد/اختياري).
- Ruff: نظيف. `tools/audit_feature_level.py`: **161/161** `implemented_needs_device_test`.
- Vitest وبناء Windows: لم تتأثر في هذه المرحلة (لا تغييرات JS/UI)؛ آخر حالة خضراء موثقة في تقرير المرحلة الأولى.

## 4) الحدود الصادقة

- تحويلات PDF المتقدمة (تخطيط/جداول) ما زالت عبر Docling الاختياري؛ المسار الأصلي يغطي نصوصًا وجداول بسيطة.
- LibreOffice fallback غير مختبر هنا (غير متوفر في بيئة القياس) — مفعّل فقط عند وجوده على جهاز المستخدم.
- كل ما يلمس UIA/Office COM يحتاج اختبار Windows حقيقي كما هو موثق في مصفوفة التتبع.
