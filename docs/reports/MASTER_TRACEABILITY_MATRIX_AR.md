
> الغرض: ربط **كل** طبقات الجرد التاريخية ببعضها وبأدلة التحقق، بمعرفاتها الأصلية المحفوظة، دون دمج أو ازدواج عدّ.
> كل رقم في هذه الوثيقة مشتق برمجيًا من الملفات المصدرية المذكورة — أوامر إعادة التوليد مذكورة لكل قسم.

## 1. طبقات الجرد الخمس (لا تُجمع معًا أبدًا)

| الطبقة | المصدر | العدد | ملاحظة صادقة |
|---|---|---:|---|
| ميزات LOKY (المانيفست المعماري) | `data/catalogs/LOKY_ARCHITECTURE_MANIFEST_AR.json` | **160** | عبر 15 مجموعة (8+12+15+8+15+7+15+12+20+25+12+1+2+1+7) — يتطلب تدقيق تنفيذ فردي (انظر §3) |
| القدرات القديمة | `data/catalogs/CAPABILITY_STATUS_AR.json` | **77** | حالة `ready/partial` القديمة ليست إثبات تنفيذ — الحالة الفعلية من المصفوفة |
| كتالوج الأنظمة الـ60 | `data/catalogs/LOKY_SYSTEMS_60_CATALOG_AR.json` | **60** | حالات التدقيق: 32 `specification_only` + 24 `partial` + 2 `implemented_needs_device_test` + 2 `needs_setup` (من `LOKY_SYSTEMS_60_AUDIT_AR.json`) — الأنظمة الـ24 الجزئية موثقة بمكوناتها الناقصة وروابط خدمات VEIO الحقيقية |
| الأنظمة الأساسية | `LOKY_UNIFIED_226_MAP_AR.json` → `systems` | **11** | تُتعقب منفصلة ولا تُضاف إلى إجمالي 237 (شرط محفوظ) |
| قدرات VEIO | `docs/encyclopedia/veio/VEIO_CAPABILITY_REGISTRY.json` | **42** | بطاقات النطاقات A–N؛ **106** إحالة `legacy_ids` فعلية |
| **الوحدة الموحدة** | `LOKY_UNIFIED_226_MAP_AR.json` → `items` | **237** | = 160 + 77 (الأنظمة الـ11 خارج العد — owner لكل عنصر منها) |

**تفكك اسم ملف «226» (شرط محفوظ):** اسم الملف تاريخي `LOKY_UNIFIED_226_MAP_AR.json` بينما محتواه الفعلي **237 عنصرًا** (counts داخلي: total 237 = catalog 160 + capabilities 77). الاسم لم يُغيَّر حفظًا للمعرفات والمراجع؛ التباين موثق هنا وفي `EXISTING_CATALOG_RECONCILIATION.md`.

## 2. توزيع الأنظمة الأساسية الـ11 على العناصر (مجموع owned = 237)

| النظام | owned | | النظام | owned |
|---|---:|---|---|---:|
| cognitive_core | 41 | | security_governance | 15 |
| multimodal_perception | 35 | | unified_memory | 11 |
| action_tool_layer | 25 | | runtime_resource | 13 |
| knowledge_truth | 24 | | experience_layer | 21 |
| reliability_recovery | 24 | | extensibility_platform | 8 |
| agent_orchestrator | 20 | | **المجموع** | **237** |

## 3. التحقق الفردي من عناصر الـ237 — الحالة الموحدة (2026-12-12)

> **توحيد التقارير:** أرقام إعادة التحقق القديمة (2026-12-05: 122 بدليل كود مُأكد / 115 مواصفة) كانت تُقاس بإبرة «ذكر المعرّف/الاسم» فقط — وهي أضعف معيار. المنهج الموحد الآن هو **تدقيق مستوى الميزة** (§3-ب) الذي يقيس التنفيذ والتمرين الوظيفي والربط والصلاحيات، وهو المرجع المعتمد قبل أي رقم نهائي.

الأمر: `python tools/audit_feature_level.py` ثم `python tools/build_feature_matrix.py`:

| القياس | النتيجة |
|---|---:|
| ميزات الكتالوج الـ160 بعد تدقيق مستوى الميزة | **160 `implemented_needs_device_test`** — صفر `requires_feature_level_audit` |
| كل ميزة من الـ160 لها تمرين وظيفي `_loky_XXX` يشغّلها ويؤكد نجاحها وفشلها | **160/160** |
| المصفوفة الموحدة (237 عنصرًا) | **234 `implemented_needs_device_test` + 3 `needs_setup`** |
| `verified_complete` | **0** — لا يُمنح إلا باختبار جهاز Windows حقيقي (شرط محفوظ) |
| ميزات منفذة+مختبَرة بلا ربط تشغيلي (فجوة موثقة) | 3: `LOKY-052`، `LOKY-116` (وحدة واحدة)، `LOKY-134` |
| فشل دليل حقيقي (ملف موجود بلا إبرة) | **0** |

### 3-ب. منهج تدقيق مستوى الميزة (الموحد)

الأداة: `tools/audit_feature_level.py` — التقرير: `LOKY_160_FEATURE_LEVEL_AUDIT_AR.json`. لكل ميزة تقيس سبعة أبعاد: وحدة التنفيذ الفعلية، عمق التنفيذ (عدد التعريفات)، التمرين الوظيفي في `tests/test_loky_evidence_*.py`، مسار الفشل المؤكد، الروابط التشغيلية (استيراد/استدعاء)، إشارات الصلاحيات، والوحدات المشتركة. التصنيف محافظ: تنفيذ+تمرين = `implemented_needs_device_test`؛ تنفيذ بلا تمرين = `partial`؛ لا تنفيذ = `specification_only`.

**لقطة تاريخية (2026-12-05، تُحفظ للمرجعية):** إعادة تحقق بالإبرة فقط سجلت 122 بدليل كود مُأكد و115 مواصفة بلا دليل و0 فشل دليل (`MATRIX_REVERIFICATION_2026-12-05.json`). الرقم القديم لا يُستخدم بعد اليوم لأي قرار — المنهج في §3-ب هو المعتمد.

## 4. الـCrosswalk — مراجعة فردية مستقلة لصفوف REVIEW

الأمر: مطابقة برمجية بين صفوف `EXISTING_CATALOG_RECONCILIATION.md` وإحالات `legacy_ids` في السجل:

| القياس | النتيجة |
|---|---:|
| صفوف REVIEW فعليًا في الجدول | **31** (وليس 41 — الرقم 41 تاريخي من دورة سابقة؛ الجدول الحالي بعد التصحيحات يضم 31) |
| صفوف تدّعي إحالة من بطاقات VEIO | 4 (`LOKY-016`→K-001,K-003 — `LOKY-048`→E-002 — `LOKY-060`→I-001 — `LOKY-115`→M-001) — **مؤكدة كلها بالسجل** |
| صفوف بلا إحالة | 27 — **مؤكدة** عدم وجود إحالة |
| تعارضات ادعاء/واقع | **0** |
| الحالة النهائية | كل الصفوف **تبقى REVIEW** — اعتماد المطابقة النهائية حق المالك (شرط محفوظ) |

## 5. كتالوج الأنظمة الـ60 — الحالة الصادقة

- من `LOKY_SYSTEMS_60_AUDIT_AR.json`: لا يوجد نظام واحد `runtime_connected` أو `verified` — **جميعها False**.
- **قيمة السلسلة النصية `'False'` محفوظة كما هي** في الكتالوج القديم (شرط: لا تحويل صامت) — التحقق أعلاه أعاد إنتاجها بقيم نصية.
- الأنظمة الـ60 **ليست** أنظمة تشغيلية مكتملة: وجود تعريف ≠ نظام عامل (تمييز محفوظ).
- **تحديث 2026-12-12:** الأنظمة الـ24 `partial` موثقة الآن بحقلَي `missing_components_ar` (المكونات الناقصة فعليًا) و`veio_service_links` (روابط كل مكون بخدمة VEIO حقيقية موجودة في الشجرة: `veio_tool_registry`، `veio_background_jobs`، `veio_session_event_store`، `luna_gate`، `outbound_guard`، وغيرها). الحقلان لا يرقّيان النظام ولا يغيّران حالته — الأمر: `python tools/enrich_systems_audit.py` ثم `python tools/sync_systems_states.py`.

## 6. طبقات الأولوية المقترحة (اقتراح — ليس قرارًا)

الأمر: `python tools/build_priority_tiers.py` — النتائج (`PRIORITY_TIERS_PROPOSED_2026-12-05.json`):

| الطبقة | العدد |
|---|---:|
| MVP (مرتبطة حقيقيًا بقدرات السيناريوهات المؤكدة الخمسة) | 36 |
| Core Foundation | 54 |
| Version 1 | 17 |
| Advanced | 24 |
| Future Expansion | 56 |
| Deferred | 50 |
| Not Recommended | 0 تلقائيًا (قرار مالك لكل عنصر) |

## 7. فجوة بيانات مكتشفة (موثقة لا مخفاة)

- إحالة `legacy_ids` واحدة من بطاقات MVP تشير إلى `20_supporting_technologies` — معرف **غير موجود** في عناصر الـ237 الموحدة (من كتالوج قديم آخر). لا يُحذف من السجل (حفظ المعرفات)؛ يُعرض على المالك ضمن قرارات التسوية.

## 8. مصادر الحقيقة (سجل ملفات)

| الحقيقة | الملف |
|---|---|
| حالة كل عنصر من 237 + أدلة | `docs/reports/FEATURE_TRACEABILITY_MATRIX_AR.json` |
| تدقيق مستوى الميزة للـ160 (الأبعاد السبعة) | `docs/reports/LOKY_160_FEATURE_LEVEL_AUDIT_AR.json` |
| تدقيق الأنظمة الستين (مصدر الحالة الوحيد) | `data/catalogs/LOKY_SYSTEMS_60_AUDIT_AR.json` |
| إعادة تحقق الأدلة (لقطة تاريخية 2026-12-05) | `docs/reports/MATRIX_REVERIFICATION_2026-12-05.json` |
| تسوية الكتالوجات + crosswalk | `docs/encyclopedia/veio/EXISTING_CATALOG_RECONCILIATION.md` |
| سجل VEIO الـ42 + الإحالات | `docs/encyclopedia/veio/VEIO_CAPABILITY_REGISTRY.json` |
| الأولويات المقترحة | `docs/reports/PRIORITY_TIERS_PROPOSED_2026-12-05.json` |
| سيناريوهات الاستخدام | `docs/research/phase2/USE_CASE_CATALOG.md` |
| أدوات إعادة التوليد | `tools/audit_feature_level.py`، `tools/enrich_systems_audit.py`، `tools/sync_systems_states.py`، `tools/verify_matrix_evidence.py`، `tools/build_priority_tiers.py`، `tools/build_feature_matrix.py` |


---

## قرار المالك D-08 — اعتماد صفوف الـCrosswalk (2026-12-05)

بنص صريح من المالك بتاريخ 2026-12-05 (التفصيل في §5 من `OWNER_DECISION_REGISTER.md`):

- **المطابقات الأربع المؤكدة معتمدة رسميًا:** LOKY-016 → VEIO-CAP-K-001/K-003؛ LOKY-048 → VEIO-CAP-E-002؛ LOKY-060 → VEIO-CAP-I-001؛ LOKY-115 → VEIO-CAP-M-001.
- **الـ27 صفًا الباقية بلا إحالة VEIO** تُعَلَّم صراحةً: **«خارج نطاق الموسوعة الحالية — قرار توسيع لاحق (Phase 4)»** — لا تُحذف ولا تُعَد ترقيمتها.
- **الإحالة الشاذة `20_supporting_technologies`** (خارج الـ237): موثقة كمصدر خارج النظام — لا تُصحَّح بصمت.
- صفا UC-13 (وصول) وUC-14 (موسوعة) يبقيان منتجات جديدة تُحسم في رؤية Phase 4.
