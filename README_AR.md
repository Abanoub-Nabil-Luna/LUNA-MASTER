# LUNA MASTER — Windows Desktop

**المشروع:** LUNA Frost Desktop، مساعد ذكاء اصطناعي عربي لسطح المكتب على Windows.

## حالة النسخة الحالية
- آخر بناء موثق ناجح سابقًا: **657 اختبارًا ناجحًا** على Windows.
- PyInstaller نجح، واختبار الإقلاع أثبت بقاء `LUNA.exe` يعمل 30.1 ثانية.
- أي تعديل لاحق على المشغّل أو البناء يُعاد التحقق منه في [GitHub Actions](https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/actions).
- اختبار الإقلاع الآلي لا يثبت عمل الواجهة والأجهزة والخدمات السحابية على جهاز المستخدم.

## تشغيل نسخة Windows الجاهزة
1. نزّل Artifact باسم `LUNA-Windows-x64` من آخر تشغيل ناجح في GitHub Actions.
2. فك مجلد `LUNA` كاملًا.
3. شغّل `Start_LUNA.bat`.
4. أول تشغيل ينشئ `.env` من `.env.example` ويفتحه؛ أضف مفاتيح الخدمات التي تستخدمها فقط واحفظ الملف.
5. أغلق المفكرة ثم شغّل `Start_LUNA.bat` مرة أخرى.

لا تنقل `LUNA.exe` منفردًا، ولا تشارك ملف `.env`.

## تشغيل نسخة المصدر
المتطلبات: Windows 10/11 x64 وPython 3.11.

```bat
install_all.bat
copy .env.example .env
run_luna.bat
```

لبناء نسخة Windows محليًا:

```bat
build_luna.bat
```

## خريطة المستودع
| المسار | المسؤولية |
|---|---|
| `main.py` | نقطة التشغيل وربط الواجهة |
| `modules/core/` | المحركات الأساسية والمزودات والذاكرة والصلاحيات |
| `modules/study/` | الدراسة والمستندات والاختبارات التعليمية |
| `modules/learning/` | التعلم والتطوير الذاتي |
| `modules/ui/` | مكونات الواجهة المشتركة |
| `modules/company/` | بدائيات حوكمة الشركة |
| `data/catalogs/` | كتالوجات المواصفات والحالة |
| `tests/` | الاختبارات |
| `tools/` | التشخيص والأدوات المساعدة |
| `packaging/windows/` | البناء والتشغيل واختبار الإقلاع |
| `docs/` | أدلة المستخدم والمطور والتقارير |

مجلد `LOK/` تاريخي/توافقي؛ لا تبدأ فيه ميزات جديدة.

## العمل الجماعي
ابدأ من:
- [نظام العمل وتوزيع المسؤوليات](docs/team/TEAM_OPERATING_MODEL_AR.md)
- [خطة تقسيم المهام](docs/team/WORK_BREAKDOWN_AR.md)
- [معايير اكتمال المهمة](docs/team/DEFINITION_OF_DONE_AR.md)
- [حالة البناء والقبول](docs/project/PROJECT_STATUS_AR.md)
- [جاهزية الوصول للمستودع](docs/team/ACCESS_READINESS_AR.md)

**قواعد أساسية:** كل مهمة تبدأ بـIssue وفرع مستقل وتنتهي بـPull Request وCI ناجح ومراجعة. لا تعديلات متوازية على `main.py`. لا تُرفع أسرار أو بيانات تشغيل أو محادثات أو دراسة إلى المستودع.

## الأمن وحدود الجاهزية
المستودع خاص. تمت إزالة ملفات بيانات التشغيل من الشجرة والتاريخ القابل للوصول عبر `main`، لكن يلزم إنهاء طلب GitHub Support لمسح cached objects (Issue #10) وحماية `main` (Issue #9) قبل دعوة الموظفين. راجع [تقرير جاهزية الوصول](docs/team/ACCESS_READINESS_AR.md).

## الاختبارات والبناء
```bat
python -m pytest -q
```

GitHub Actions يجري اختبارات Windows وبناء PyInstaller وفحص الحزمة واختبار الإقلاع. راجع [فهرس التوثيق](docs/README.md).

> السجل التفصيلي السابق محفوظ في [README_LEGACY_LOK_AR.md](docs/archive/README_LEGACY_LOK_AR.md)، وهو مرجع تاريخي وليس تعليمات النسخة الحالية.
