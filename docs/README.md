# فهرس توثيق VEIO

اسم التطبيق هو VEIO (فيو)، واسم شخصية المساعد LUNA (لونا).

تم تنظيم وثائق المشروع حسب الغرض. يبدأ هذا الفهرس من أدلة التشغيل، ثم مواصفات المنتج، ثم الأبحاث والتقارير المرجعية. تقارير المراجعة المؤرخة هي لقطات تاريخية؛ راجع تاريخ كل تقرير وREADME الرئيسي قبل اعتماد أي حالة حالية.

## الأدلة التشغيلية
- **دليل المستخدم الموحد (الوحيد)** — [دليل المستخدم — VEIO (شخصية LUNA)](guides/README_VEIO_FROST_START_AR.md): التشغيل، الإعداد، الأوامر النصية من الكود، وأدلة كل ميزة. (الدليل السابق README_VEIO_MASTER_AR.md أصبح توجيهًا لهذا الدليل)
- تعليمات الحزمة الجاهزة داخل ZIP — [packaging/windows/README_FIRST_AR.txt](../packaging/windows/README_FIRST_AR.txt)
- [أدوات الدراسة والوسائط](guides/MEDIA_STUDY_TOOLS_AR.md)
- [البدء السريع بمركز الدراسة](guides/STUDY_CENTER_QUICKSTART_AR.md)
- [كتالوج أدوات الدراسة](guides/STUDY_TOOLKIT_CATALOG_AR.md)
- [ذكاء الويب](guides/WEB_INTELLIGENCE_AR.md)
- [دليل المطور](guides/DEV_GUIDE_AR.md)

## مواصفات المنتج والقرارات
- [رؤية المنتج وPRD المعتمد](project/PRODUCT_VISION_AND_PRD.md)
- [سجل قرارات المالك D-01…D-09](preparation/OWNER_DECISION_REGISTER.md)
- [خطة تنفيذ Phase 4](plans/PHASE4_IMPLEMENTATION_PLAN_AR.md)
- [خارطة المراحل الكبرى لمشروع LUNA — المواصفات ومعايير القبول](plans/LUNA_SEVEN_PHASE_ROADMAP_AR.md)
- [خطة إغلاق القدرات على مراحل — الحالة الموحد ومعايير الخروج](plans/LUNA_CAPABILITY_CLOSEOUT_PLAN_AR.md) (تُحدَّث مع كل دمج)
- [قبول دورة حياة متصفح المحادثات على Windows](plans/BROWSER_SESSION_LIFECYCLE_WINDOWS_ACCEPTANCE_AR.md)

## الأبحاث والمصادر الخارجية
- [فهرس أبحاث GitHub ومكتبة الاستيراد](research/README.md)
- [مقارنة مشاريع GitHub مع LUNA](research/GITHUB_COMPARISON_2026-12-05_AR.md)
- [تدقيق أفضل المصادر المفتوحة لتطوير VEIO/LUNA — 13 ديسمبر 2026](research/VEIO_BEST_OF_GITHUB_AUDIT_2026-12-13_AR.md)
- [المكونات التي تم تكييفها داخل LUNA](research/GITHUB_COMPONENTS_ADOPTED.md)
- [حالة تفعيل وربط القدرات السبعة عشر داخل LUNA](research/CAPABILITY_ACTIVATION_STATUS_AR.md)
- [مكتبة الشيفرات الخارجية والتراخيص](../third_party/README.md)
- [موسوعة قدرات VEIO](encyclopedia/veio/README.md) — مرجع تصنيفي، وليس شيفرة تشغيل.

## الحالة ومصادر الأرقام
- [ملخص حالة المشروع ونتائج CI الحالية](../README.md#الحالة-الحالية).
- [مصفوفة تتبع الخصائص المولّدة](reports/FEATURE_TRACEABILITY_MATRIX_SUMMARY_AR.md) — تاريخ التوليد محفوظ داخل ملف JSON المرتبط.
- [سجل التدقيق للأنظمة الستين](../data/catalogs/LOKY_SYSTEMS_60_AUDIT_AR.json) هو المصدر المعتمد للحالات؛ الكتالوج الوصفي مشتق منه.

## كتالوجات البيانات المرجعية
- [كتالوجات القدرات والأنظمة وحالة التنفيذ](../data/catalogs/README.md)

## التقارير
تقارير التنفيذ والإصلاح والمراجعات وسجلات التحديث موجودة في [reports/](reports/)، ومنها:
- [تقرير تنظيم المستودع ومصدر الاستيرادات](reports/REPOSITORY_HOUSEKEEPING_AND_IMPORT_PROVENANCE_2026-12-05_AR.md)
- [تقرير إغلاق مراجعة توقيع الإضافات وأصل الحزمة](reports/EXTENSION_SIGNATURE_ORIGIN_AUDIT_2026-12-12_AR.md)
- [نموذج تهديد ومخاطر التحكم المحلي والبعيد](reports/LOCAL_REMOTE_CONTROL_THREAT_MODEL_2026-12-12_AR.md)

## التجهيز والأمان
- [حالة الجاهزية](preparation/PREPARATION_READINESS.md)
- [تدقيق مسارات تنفيذ الأمان](preparation/SECURITY_EXECUTION_PATH_AUDIT.md)
- [مستند طلب دعم GitHub لتنظيف البيانات التاريخية](support/GITHUB_SUPPORT_REQUEST_AR.md)

## الاختبارات
اختبارات المشروع موجودة في [tests/](../tests/).
