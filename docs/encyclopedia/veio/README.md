# VEIO Capability Encyclopedia — Phase 3

> **الحزمة المرجعية الرسمية لقدرات VEIO** — Canonical Capability Encyclopedia
> تاريخ الإصدار: 2026-12-04 · الإصدار: 1.2-closeout (تدقيق الأدلة 1.1-audit + دورة الإغلاق 2026-12-05) · الحالة: مرجع تصنيفي بعد إغلاق Phase 3؛ الـPRD وسجل قرارات المالك معتمدان بتاريخ 2026-12-05

> **مطابقة الكتالوجات — 19 ديسمبر 2026:** الحصر التشغيلي الحالي هو 238 عنصرًا (161 ميزة + 77 قدرة) و60 نظامًا. هذا يختلف عن لقطة crosswalk التاريخية في `EXISTING_CATALOG_RECONCILIATION.md` المؤرخة في 4 ديسمبر. هذه الموسوعة ما زالت 42 بطاقة تصنيفية مرجعية، ولا تُحمّل في runtime ولا تمثل عدد ميزات VEIO المنفذة.

---

## 1. ما هذه الحزمة (What this is)

هذه الحزمة هي **المرجع الكانوني لتصنيف القدرات** المقترحة لمنتج VEIO المستقبلي، وليست مرجعًا لحالة التنفيذ الحالية وحدها أو بديلًا عن سجل قرارات المالك. هي تُترجم نتائج بحث المرحلة الثانية (`docs/research/phase2/`) إلى بنية قدرات مُعرَّفة بدقة: كل قدرة لها هوية ثابتة، غرض، سلوك وظيفي، تبعيات، خيارات تقنية، نموذج أمني، معايير جودة، وأدلة.

**هذه الحزمة ليست:**

- ❌ مستند متطلبات منتج نهائي (PRD) — معايير القبول هنا **مسودات على مستوى القدرة** وليست متطلبات معتمدة من المالك.
- ❌ قرار معماري نهائي — الخيارات التقنية مُوثقة دون اختيار مزوّد نهائي.
- ❌ تنفيذ إنتاجي — لا يوجد أي تغيير في سلوك التطبيق أو كود التشغيل.
- ❌ كتالوج منافس للكتالوجات الحالية — بل **طبقة كانونية أعلى** تربط كتالوجات LUNA/LOKY الحالية بعالم القدرات المقصود.

**العلاقة بين الهويات:**
- **VEIO** = رؤية المنتج المستقبلي وهويته الشاملة.
- **LUNA** = المساعد الحالي وأساس التنفيذ الموجود.
- **LOKY/LUNA identifiers** = معرّفات تقنية/تاريخية في المستودع تظل قابلة للتتبع دون إعادة تسمية.

---

## 2. محتويات الحزمة (Package contents)

| # | الملف | الغرض |
|---|---|---|
| 0 | `README.md` | هذا الملف — الفهرس والقواعد العامة |
| 1 | `VEIO_CAPABILITY_TAXONOMY.md` | تعريفات القدرة/القدرة الفرعية/الميزة/المكوّن، أبعاد الحالة الأربعة، والنطاقات A–N |
| 2 | `CAPABILITY_CARD_TEMPLATE.md` | مخطط بطاقة القدرة الكانوني (11 قسمًا إلزاميًا) |
| 3 | `VEIO_CAPABILITY_REGISTRY.json` | سجل القدرات المقروء آليًا (بيانات مرجعية فقط — **غير متصل بأي runtime**) |
| 4 | `VEIO_CAPABILITY_REGISTRY_SCHEMA.json` | مخطط JSON Schema للتحقق من صحة السجل |
| 5 | `EXISTING_CATALOG_RECONCILIATION.md` | الجسر الكامل (crosswalk) مع الكتالوجات الحالية: 161 ميزة، 77 قدرة، 60 نظامًا، 238 عنصرًا موحّدًا، 11 نطاقًا إضافيًا |
| 6–19 | `DOMAIN_A_…` … `DOMAIN_N_…` | 14 مستند نطاق، بطاقات لكل قدرة |
| 20 | `VEIO_CAPABILITY_DEPENDENCY_GRAPH.md` | خريطة التبعيات بين القدرات والنطاقات |
| 21 | `VEIO_CAPABILITY_PRIORITY_MATRIX.md` | مصفوفة الأولويات ومعيار التقييم (rubric) |
| 22 | `VEIO_CAPABILITY_GAPS_AND_OWNER_DECISIONS.md` | الفجوات والقرارات المطلوبة من المالك |
| 23 | `PHASE3_ENCYCLOPEDIA_EXECUTIVE_SUMMARY.md` | الملخص التنفيذي وجاهزية المرحلة 4 |
| 24 | `VALIDATION_EVIDENCE.md` | أدلة التحقق بالطبقات (بنيوي/مرجعي/أدلوي) عبر الأداة المودعة `tools/validate_registry.py` — النتيجة الفعلية 15/15 PASS + حدود التحقق والقيود |

---

## 3. كيف تُقرأ الحزمة (Navigation)

1. **للنظرة السريعة:** ابدأ بـ `PHASE3_ENCYCLOPEDIA_EXECUTIVE_SUMMARY.md`.
2. **لفهم القواعد:** `VEIO_CAPABILITY_TAXONOMY.md` يعرّف ما يُعدّ "قدرة" وكيف تُقرأ أبعاد الحالة الأربعة.
3. **لربط الكتالوجات الحالية بالقدرات:** `EXISTING_CATALOG_RECONCILIATION.md` — لا تقم ببناء أي شيء على أرقام كتالوج قديم قبل مراجعته.
4. **لاستكشاف نطاق:** افتح ملف `DOMAIN_X_…` المطابق.
5. **للاستهلاك الآلي:** `VEIO_CAPABILITY_REGISTRY.json` + `SCHEMA` — الكود المصدر للحقيقة (single source of truth) لبطاقات القدرات؛ مستندات Markdown مولّدة منه وتُتحقق آليًا من اتساقها. قبل الاعتماد على السجل في أي بناء آلي، راجع أدلة التحقق في `VALIDATION_EVIDENCE.md` (15/15 PASS عبر `python docs/encyclopedia/veio/tools/validate_registry.py`).

---

## 4. قواعد الحالة (Status conventions) — ملخص إلزامي

**أبعاد الحالة الأربعة مستقلة دائمًا. لا تخلط بينها أبدًا:**

| البُعد | السؤال الذي يجيب عنه | القيم الممكنة |
|---|---|---|
| **A. Evidence status** | ما مستوى الأدلة الخارجية على أن التقنية قابلة للتنفيذ؟ | VERIFIED_PRODUCTION / OFFICIAL_PREVIEW / RESEARCH_ONLY / COMMUNITY_REPORTED / PARTIALLY_SUPPORTED / INSUFFICIENT_EVIDENCE / NEEDS_INVESTIGATION |
| **B. LUNA implementation status** | ماذا يوجد فعلًا في مستودع LUNA؟ | VERIFIED_IMPLEMENTED / IMPLEMENTED_NEEDS_DEVICE_TEST / PARTIALLY_IMPLEMENTED / SPECIFICATION_ONLY / NOT_IMPLEMENTED / NOT_AUDITED / LEGACY_OR_DEPRECATED |
| **C. VEIO product decision status** | ما موقف قرار المنتج؟ | RESEARCH_CANDIDATE / RECOMMENDED_FOR_OWNER_REVIEW / OWNER_APPROVED / DEFERRED / NOT_RECOMMENDED / REJECTED_BY_OWNER |
| **D. Priority** | متى يجب بناؤها؟ | P0 (أساس تمكيني) / P1 (مميّز أساسي) / P2 (متقدم) / P3 (تجريبي) / HOLD |

**قواعد صارمة:**
- لا يُضبط `OWNER_APPROVED` إطلاقًا من فريق العمل — المالك وحده.
- وجود ملف/كلاس في الكود لا يعني `VERIFIED_IMPLEMENTED` — الإثبات يأتي من كود + اختبار + مسار تشغيل فعلي.
- `ready` في `CAPABILITY_STATUS_AR.json` تعني حالة كتالوجية وليست إثبات إنتاج مُتحقق منه.
- معيار الأولوية P0–P3 معرّف بكائنات قابلة للقياس في `VEIO_CAPABILITY_PRIORITY_MATRIX.md` — لا أرقام عشوائية.

---

## 5. الإصدار والصيانة (Versioning)

- الإصدار المرجعي الحالي: **1.2-closeout** — موسوعة تصنيفية بعد إغلاق Phase 3؛ ليست PRD ولا خطة تنفيذ إنتاجية.
- المعرفات الكانونية `VEIO-CAP-[DOMAIN]-[NNN]` **لا تُغيَّر ولا يُعاد ترقيمها بعد النشر أبدًا**. القدرات الملغاة تُوسم `DEFERRED/NOT_RECOMMENDED` ولا تُحذف.
- معرّفات LOKY/LUNA التاريخية تُحفظ كما هي في الحقل `legacy_ids` — دون تعديل أو دمج.
- أي تعديل على السجل يجب أن يمر بالتحقق (`python docs/encyclopedia/veio/tools/validate_registry.py` — رمز خروج 0) قبل الدمج.

---

## 6. حدود النطاق (Scope boundaries)

هذه الحزمة **وثائق وبيانات مرجعية فقط**:

- ❌ لا تعديل على `main.py` أو أي وحدة تشغيل.
- ❌ لا تعديل على ملفات JSON الكتالوجية في `data/catalogs/` (تصحيحات العدّ الوثائقية فقط في `README.md` — موثقة في `EXISTING_CATALOG_RECONCILIATION.md`).
- ❌ لا إضافات تبعيات، ولا بناء MCP registry، ولا تنفيذ Skills/TTS/ASR/agents.
- ❌ لا تغيير في سياسات الأذونات أو الأمن.
- ✅ سجل القدرات JSON **غير محمَّل في التطبيق ولا متصل بأي نظام تشغيل** — ملف مرجعي للقراءة والتحقق فقط.

قرارات المالك الحالية محفوظة في `docs/preparation/OWNER_DECISION_REGISTER.md`، ورؤية المنتج وحدود MVP/V1 في `docs/project/PRODUCT_VISION_AND_PRD.md`. الملف `VEIO_CAPABILITY_GAPS_AND_OWNER_DECISIONS.md` لقطة تاريخية من مرحلة البحث ولا يعلو على السجل والـPRD.
