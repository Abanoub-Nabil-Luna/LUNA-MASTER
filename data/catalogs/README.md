# كتالوجات LUNA وLOKY المرجعية

هذا المجلد مخصص لملفات JSON الوصفية وكتالوجات المواصفات والحالة، وليس لبيانات المستخدم أو بيانات التشغيل.

| الملف | الغرض |
|---|---|
| `CAPABILITY_STATUS_AR.json` | حالة تنفيذ 78 بندًا في مركز المهارات |
| `LOKY_ARCHITECTURE_MANIFEST_AR.json` | الأنظمة الأساسية والميزات المعمارية الـ160 |
| `LOKY_CAPABILITY_DOMAINS_10_20_AR.json` | نطاقات ومجموعات القدرات |
| `LOKY_SYSTEMS_60_CATALOG_AR.json` | سجل الأنظمة الستين |
| `LOKY_UNIFIED_226_MAP_AR.json` | خريطة العناصر الموحدة الـ226 |
| `LOKY_V5_CAPABILITIES_100.json` | كتالوج القدرات الذي يقرأه محرك LOKY V5 |
| `LOKY_V5_CAPABILITIES_80.json` | لقطة أقدم لكتالوج القدرات |
| `LOKY_V5_FILE_PROVENANCE.json` | مصدر الملفات وتاريخ دمجها |

يتم تحميل كتالوج القدرات الـ100 من هذا المسار بواسطة `modules/core/loky_v5_capabilities.py`. يدعم المحرك مؤقتًا المسار القديم في جذر المشروع للتوافق مع نسخ سابقة.
