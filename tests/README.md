# اختبارات VEIO

توجد مجموعة اختبارات تطبيق VEIO المكتبي في `tests/`. إعداد `pytest.ini` يحدد:

- `testpaths = tests` — مجموعة الاختبارات التي تُكتشف افتراضيًا.
- مسارات الاستيراد الخاصة بـ`modules/core` و`modules/study` و`modules/learning` و`modules/ui` و`modules/company`.
- أنماط الملفات `test_*.py` و`*_test.py`.
- استبعاد `.git` والبيئات الافتراضية والكاش و`LOK` و`self_improvement_data` من إعادة الاستكشاف.

## التشغيل

من جذر المستودع وعلى بيئة Python مجهزة باعتماديات الاختبار:

```powershell
python -m pytest tests -q
```

لتشغيل حارس الكتالوجات وحده:

```powershell
python -m pytest tests/test_catalogs_single_source.py -q
```

لتشغيل اختبار واجهة محدد:

```powershell
python -m pytest tests/test_glass_ui_merge.py -q
```

## تقسيم الاختبارات

- ملفات `test_group_*` واختبارات `test_phase*`: مجموعات القدرات والتكاملات.
- `test_voice*` و`test_speech.py`: الصوت والتعرف والنطق.
- `test_study*` و`test_media_study_tools.py`: الدراسة والوسائط التعليمية.
- `test_*memory*` و`test_chat*`: الذاكرة والمحادثات.
- `test_*safety*` و`test_*backup*` و`test_self_improvement_guards.py`: الأمان والنسخ الاحتياطي والحوكمة.
- `test_ui_*.py` و`test_glass_ui_merge.py`: مكونات الواجهة، Violet Glass، التنقل ومساحات المشاريع.
- `tests/functional/` و`tests/generated/`: اختبارات تكامل/عقود واختبارات مولّدة؛ افحص متطلبات كل مجموعة قبل تشغيلها منفردة.

## حدود القبول

اختبارات Qt offscreen واختبارات mocks/fakes تثبت العقود التي تغطيها فقط؛ لا تُثبت تشغيل ميكروفون أو كاميرا أو متصفح أو GPU أو مزود API على جهاز المستخدم. اختبارات الأجهزة والخدمات الخارجية يجب أن تكون منفصلة، وأن تتطلب إعدادًا أو موافقة صريحة حيث يلزم.

**آخر مراجعة CI في 19 ديسمبر 2026:** بوابة الجودة فشلت في اختبار عقد واحد لواجهة Violet Glass (289 passed / 1 failed). كما فشل اختبار إقلاع نسخة Windows المعبأة. راجع جدول الحالة في [README الرئيسي](../README.md#الحالة-الحالية) قبل اعتبار أي مجموعة قبول نهائية.
