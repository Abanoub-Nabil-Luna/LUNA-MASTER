# اعتماد DuckDB للتحليل الجدولي المحلي — 12 ديسمبر 2026

## القرار الهندسي

توسيع محلل CSV الحالي بمحرك DuckDB اختياري لتحليل CSV وParquet وJSON وJSONL وNDJSON. لا يُحذف محلل Python القياسي؛ يظل fallback خفيفًا عند غياب الحزمة. أداة DuckDB لا تعرض SQL ولا تعيد سجلات المصدر أو قيم الفئات.

## المصدر والترخيص والتوافق

- المصدر: https://github.com/duckdb/duckdb وhttps://github.com/duckdb/duckdb-python
- النسخة: DuckDB 2.0.1، مثبتة في requirements-optional.txt.
- الترخيص: MIT؛ نص الترخيص محفوظ في THIRD_PARTY_LICENSES/duckdb-MIT.txt.
- يتطلب DuckDB 2.0 Python 3.11+، ويتوفر wheel لويندوز x64. راجع https://pypi.org/project/duckdb/2.0.1/.
- واجهات القراءة والعلاقات: https://duckdb.org/docs/current/clients/python/relational_api.
- ضوابط أمان المحرك: https://duckdb.org/docs/current/operations_manual/securing_duckdb/overview وhttps://duckdb.org/docs/current/operations_manual/securing_duckdb/securing_extensions.

## ما تم دمجه

| الملف | الوظيفة |
|---|---|
| modules/core/luna_data_analysis.py | حارس واحد لمسارات الملفات والصيغ والأحجام؛ محلل CSV القديم باقٍ. |
| modules/core/luna_duckdb_analysis.py | محول VEIO مقيّد لملف محلي واحد وإرجاع إحصاءات مجمعة فقط. |
| modules/core/luna_capability_runtime.py | حالة تشغيلية وأداة analyze_local_dataset_duckdb. |
| requirements-optional.txt | تثبيت DuckDB اختياريًا بإصدار 2.0.1. |
| VEIO.spec | جمع حزمة DuckDB فقط عند تثبيتها، وتضمين إشعار MIT. |
| tests/test_luna_duckdb_analysis.py | تغطية الصيغ والصلاحيات وحدود الموارد وتسرب القيم الخام. |

## حدود الأمان

1. الملف يُحل عبر حارس مسارات LUNA: مجلد المشروع أو Desktop أو Downloads أو Documents أو Pictures فقط.
2. ملف واحد محدد، بلا wildcards أو URL أو مسارات بعيدة، والحد الأقصى 256 MiB.
3. يتصل DuckDB بقاعدة in-memory، وذاكرة 512 MiB، ومجلد spill مؤقت حتى 512 MiB، وخيطين كحد أقصى.
4. يسمح المحرك بالوصول إلى المسار المحلي الذي تم التحقق منه ومجلد spill المؤقت فقط، ثم يُعطّل enable_external_access وتُقفل الإعدادات قبل التحليل.
5. تعطيل التثبيت التلقائي للإضافات، ومخازن الإضافات المخصصة، وإضافات المجتمع، والأسرار الدائمة. يمكن تحميل Core JSON/Parquet extensions الموجودة محليًا فقط؛ غيابها يؤدي إلى فشل مغلق دون تنزيل تلقائي.
6. لا يقبل أي حقل SQL من المستخدم أو النموذج. تُبنى تعبيرات التجميع داخل المحول، وتُقتبس أسماء الأعمدة قبل استخدامها.
7. كل قراءة تتطلب موافقة privacy_read الحية. لا كتابة ملفات ولا ATTACH ولا COPY ولا استعلامات حرة.
8. المخرجات مقتصرة على أسماء الأعمدة وأنواعها وعدد الصفوف والقيم المفقودة والمميزة وإحصاءات الأعمدة الرقمية. لا صفوف ولا قيم تصنيفية.

## ما لم يُدّعَ

- هذا ليس استبدالًا لبرنامج Excel، ولا محرك SQL عامًا، ولا محررًا للبيانات.
- لا يوجد ادعاء بتحسن السرعة على جهاز E7450 قبل قياس فعلي.
- الاعتماد اختياري وغير مثبت تلقائيًا على جهاز المستخدم، وبلا تنزيل نماذج/إضافات أثناء تشغيل VEIO.
- إذا كانت إضافة JSON/Parquet غير متاحة محليًا، يفشل ذلك التنسيق برسالة عامة؛ لا يوجد fallback شبكي.

## اختبار الإغلاق المطلوب

- pytest على المحول والتكامل.
- Ruff وWindows packaging مع التحقق من وصول إشعار الترخيص.
- تجربة CSV/JSON/JSONL/Parquet حقيقية على Windows.
- قياس Peak RAM وزمن ملفات 5/25/100/256 MiB على جهاز 8GB. لا تعتمد 256 MiB كحد عملي للجهاز قبل القياس.
