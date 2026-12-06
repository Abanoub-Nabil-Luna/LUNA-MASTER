# دليل المطور — LUNA-MASTER

هذا الدليل لمن يطور داخل المشروع. دليل المستخدم في [README_LUNA_FROST_START_AR.md](README_LUNA_FROST_START_AR.md).

## بنية المشروع

```
main.py                     نقطة التشغيل (توجيه الأوامر والواجهة — تفكيك تدريجي جارٍ)
lok_ui_kit.py               أدوات واجهة PySide6 مشتركة
luna_design/                نظام التصميم Frost: tokens.py (رموز)، themes.py (ثيمات)، qss.py (أنماط)
modules/core/               العقل والذاكرة والوكلاء والأمان والموجه والقدرات والسجلات
modules/study/              مركز الدراسة والوسائط (StudySuite، PDF، صوت، بودكاست)
modules/learning/           التطور والتخصيص (تحسين ذاتي، تعلم مستقل، محرك استباقي)
modules/company/            حوكمة فريق LUNA الداخلي
data/catalogs/              كتالوجات القدرات والأنظمة (مصادر الحقيقة الموثقة)
tests/                      pytest — كل اختبارات الوحدات والمراحل وE2E للدراسة
packaging/windows/          ملفات الحزمة: Start_LUNA.bat، smoke_test.ps1، تعليمات
tools/                      مولدات ومدققون (build_feature_matrix.py، sync_systems_states.py)
docs/                       فهرس التوثيق (guides/، team/، reports/، archive/)
```

## التشغيل والتطوير

```bash
pip install -r requirements.txt
cp .env.example .env        # أضف مفتاح مزود واحد على الأقل — لا ترفع .env أبدًا
python main.py              # تشغيل التطبيق
python -m pytest tests/ -q  # كل الاختبارات (يجب أن تكون خضراء قبل أي PR)
```

## قواعد التطوير الصارمة

1. **مصدر حقيقة واحد لكل حالة:**
   - حالة الميزات → `docs/reports/FEATURE_TRACEABILITY_MATRIX_AR.json` (تُولَّد فقط عبر `tools/build_feature_matrix.py` — لا تعديل يدوي).
   - حالة الأنظمة الستين → `data/catalogs/LOKY_SYSTEMS_60_AUDIT_AR.json` ثم المزامنة عبر `tools/sync_systems_states.py` (تُحدّث الكتالوج و`loky_system_registry.py` معًا).
   - بعد تشغيل pytest تتغير الطوابع الزمنية في `docs/reports/` — `git checkout -- docs/reports/` قبل الكوميت ما لم تكن التغييرات مقصودة.

2. **مفردات الحالات المسموحة (سبع فقط):** `verified_complete`، `implemented_needs_device_test`، `partial`، `needs_setup`، `specification_only`، `blocked`، `deprecated`. لا تصنّف ميزة جاهزة لوجود اسمها أو ملفها.

3. **`runtime_connected` و`verified`** في سجل الأنظمة لا يصيران `true` إلا بعد ربط تشغيلي صريح من كود التطبيق واختبار حقيقي موثق على Windows.

4. **لا تكرار وظائف:** عند وجود نسختين استخرج الأفضل من كلتيهما في تنفيذ ثالث محسّن. الأنظمة المتداخلة في كتالوج الستين تُوحَّد عبر الربط في المصفوفة قبل أي تنفيذ مستقل.

5. **الاختبارات تحمي السلوك:** لا تعدّل اختبارًا ليخفي فشلًا. إن كان الاختبار نفسه خاطئًا، أصلحه مع الحفاظ على اختبار السلوك الفعلي.

6. **Git:** فروع من آخر `main`، PR واحد لكل دفعة بقالب `.github/pull_request_template.md`، لا force push ولا تعديل main مباشرة، لا `.env` أو مفاتيح أو بيانات مستخدم.

## إضافة وحدة جديدة

1. ضعها في الحزمة المناسبة (`modules/core` للأنظمة المشتركة، `modules/study` للدراسة والوسائط...).
2. أضفها إلى `pythonpath` في `pytest.ini` إن كانت حزمة استيراد مباشر جديدة.
3. اكتب اختبار وحدة في `tests/` يغطي الحالة الطبيعية والحدية والخطأ.
4. إن كانت وظيفة جديدة مرئية للمستخدم: أضف مدخلها في أوامر المحادثة بـ `main.py` مع رسالة أوفلاين آمنة (نمط `_try_llm` يرجع None بلا نموذج).
5. حدّث حالة الوظيفة في الكتالوجات المناسبة عبر الأدوات (لا يدويًا).

## الأنماط الثابتة في الكود

- **أوفرلين آمن:** دوال LLM تستخدم `_try_llm` وتُرجع بديلًا محليًا مفيدًا عند غياب النموذج — لا استثناءات للمستخدم بسبب غياب مفتاح.
- **تطبيع عربي:** استخدم `_norm()` للمطابقة النصية العربية.
- **أوامر المحادثة:** regex عربية مع `add_chat_message('LOKY', ..., '#00d9ff'); finish_attached_files(); return True`.
- **متجر بيانات الدراسة:** `StudySuite` عبر `_rows()/_save_rows()` في `self.paths` — JSON قابل للنسخ الاحتياطي.

## الهوية البصرية — LUNA Jade والثيمات وFrosted Glass وStateBanner

- **مصدر الحقيقة الوحيد:** `luna_design/` — `tokens.py` (مسافات/زوايا/خطوط/أحجام)، `themes.py` (لوحات الأدوار + accents)، `qss.py` (توليد QSS)، `banner.py` (بانرات الحالة)، `glass.py` (الزجاج المصنفر).
- **الثيمات:** `dark` / `light` / `system` / `frost` / `frost_dark` عبر `UI.set_theme(name, accent)`؛ الثيم الفاتح والداكن مصممان مستقلان في هوية «LUNA Jade» (خلفيات أرضية فيروزاتية هادئة `#eef2f1`/`#0f1312` وأسطح نقية، أمال الحالات خضري/كهرباني/أحمر من tokens موحدة)؛ `system` يُراد النمط من النظام ويتبع تغيّره. الـaccent الافتراضي «ياقوتي» (`jade`) مع بدائل أزرق ليلي/بنفسجي/وردي/عنبي، واختيار المستخدم محفوظ في `PARTIAL_FEATURES.state`.
- **الصفحة الرئيسية AYO Frost:** القائمة الجانبية الموسومة (216px: Home/Chat/Agents/Memory/Study/Voice/Files/Vision + Settings + بطاقة Pro)، الشريط العلوي (بحث/إشعارات/حساب/أزرار نافذة)، الترحيب (تحية حسب الوقت + اسم المستخدم + الكرة الزجاجية `HeroOrbButton` 168px)، 4 بطاقات سريعة (`QuickCard`)، لوحة «نظرة سريعة» (`sync_overview_panel` يحدّثها من الحالة الفعلية: `MODEL_ROUTER`/`CHAT_DATA`/الثيم)، وشريط السؤال السفلي (`_send_from_home` يمرر النص إلى `send_message` الحقيقية). كل تنسيق الصفحة في `_frost_home_qss` داخل `luna_design/qss.py` من أدوار الثيم فقط — أي قاعدة QSS جديدة لها جانب فيزيائي يجب أن تكون direction-aware.
- **الخطوط:** 13 خطًا في `assets/fonts/` تُسجَّل عبر `QFontDatabase.addApplicationFont` عند الإقلاع وتُحزم تلقائيًا عبر `LUNA.spec`.
- **Frosted Glass:** يُطبَّق تلقائيًا عند الإقلاع — acrylic على Windows 11 (build ≥ 22000)، blur-behind على Windows 10 (build ≥ 10240)، ولا شيء خارجهما. للتعطيل: `LUNA_GLASS=0`. عند نجاحه تُطبع `[LUNA] Frosted Glass: <mode>`. فعله الحقيقي (شكل الـblur والأداء) يحتاج اختبارًا على جهاز Windows — غير قابل للتحقق في CI.
- **StateBanner:** `show_state_banner(state, title, message, timeout_ms)` — حالات `loading/empty/error/success/confirm`، QSS مولَّد من `banner_qss` داخل `window_qss` فيتبع الثيم تلقائيًا. حالياً مربوط بـ`flash_hint` وأخطاء المحادثة وتبديل الاستماع النشط؛ حالة `loading` متاحة في الواجهة البرمجية ولم تُربط بمؤشر «يفكر» الموجود (typing_label) تجنبًا للتكرار.
- **لوحة الأوامر (Ctrl+K):** وحدة `modules/ui/command_palette.py` تُستورد في `main.py` عبر `from command_palette import CommandPalette` (المسار متاح وقت التشغيل وفي `pytest.ini`). الاختصار `Ctrl+K` وزر `⌘K` في الترويسة يفتحان `_open_command_palette()` التي تبني الأوامر من `_build_palette_commands()` (كل أمر `run=lambda` يربط وظيفة حقيقية). التنسيق من `command_palette_qss()` في `luna_design` — يُعاد تطبيقه عند كل فتح فيتتبع الثيم/الخط/الاتجاه. الدوال النقية `normalize_query`/`filter_commands` قابلة للاختبار بلا Qt؛ الوحدة تحمّل Qt بشكل محمي لبيئات headless.
- **RTL/LTR:** الواجهة عربية أولًا؛ اتجاه التطبيق مخزون ومحفوظ عبر `luna_design.set_layout_direction()/layout_direction()` ومرآته في `lok_ui_kit` والمرث المستخدم `layout_direction` في `PARTIAL_FEATURES.state`. قواعد QSS الاتجاهية (حد الـsidebar، محاذاة chip، عنوان الـGroup، padding الـقوائم) تُولَّد حسب الاتجاه — أي قاعدة جديدة لها جانب فيزيائي واحد يجب أن تكون direction-aware وليست ثابتة.

## CI والإصدار

- GitHub Actions: «Full tests and Windows x64 package» لكل PR — pytest كامل + بناء حزمة Windows + تحقق ملفات الحزمة (بما فيها VERSION) + اختبار سلامة ZIP (فك ضغط والتحقق من LUNA.exe) + بصمة SHA256 تُرفع مع الحزمة.
- **مصدر الإصدار الوحيد:** ملف `VERSION` في الجذر (مثال `0.2.0`) — يُحزم داخل الحزمة ويُتحقق من تطابقه في CI. حدّثه و`VERSION_INFO_AR.txt` و[CHANGELOG.md](../../CHANGELOG.md) معًا عند الإصدار (اختبارات `test_release_integrity.py` تفرض التوافق).
- Smoke test للحزمة: `packaging/windows/smoke_test.ps1 -PackageDirectory <مسار>` (يقيس بدء تشغيل LUNA.exe).
- فحص متطلبات الجهاز للمستخدم النهائي: `packaging/windows/check_device_requirements.ps1` (Windows 10+، ذاكرة 4 GB، مساحة 2 GB).
- **التحقق من سلامة الحزمة على الجهاز:** `Get-FileHash LUNA-Windows-x64.zip -Algorithm SHA256` وقارنه بمحتوى ملف `.sha256` المرفق مع الـartifact.
- الإصدارات موثقة في [CHANGELOG.md](../../CHANGELOG.md)؛ حدّثه مع كل دفعة مدمجة.
- ما لم يُختبر على Windows حقيقيًا يُذكر صراحة في الـPR (قسم «ما لم يتم اختباره»).


## محرك PDF المتقدم الاختياري (Docling)

قارئ PDF الأصلي يظل الافتراضي. عند الحاجة إلى ترتيب قراءة أفضل واستخراج الجداول من الملفات المعقدة أو الممسوحة، يوجد مسار Docling اختياري محلي:

1. شغّل install_docling_optional.bat أو نفّذ python -m pip install -r requirements-docling.txt.
2. نزّل نماذج Docling بنفسك إلى models/docling، مثلًا: docling-tools models download --all --output-dir "models/docling". هذا تنزيل يدوي، وليس عند فتح VEIO أو قراءة ملف.
3. ثبّت Tesseract على Windows وتأكد من وجود اللغتين ara وeng عبر tesseract --list-langs.
4. في .env اضبط LOKY_DOCUMENT_BACKEND=docling وLOKY_DOCLING_ARTIFACTS_PATH على مجلد النماذج المحلي.

المحول يقبل ملف PDF محليًا فقط، ويشترط مجلد النماذج، ويعطّل الخدمات البعيدة والإضافات الخارجية. إذا لم تُعد Docling أو النماذج، أبقِ LOKY_DOCUMENT_BACKEND=native. وضع auto يستخدم Docling فقط عندما تكون الحزمة ومجلد النماذج موجودين؛ وإلا يرجع للمسار الأصلي. لا نرفع حالة OCR إلى «جاهزة» قبل اختبار مستندات عربية فعلية على Windows.
