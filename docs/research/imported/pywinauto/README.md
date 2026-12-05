# pywinauto — مرجع مستورد إلى LUNA

- المصدر: https://github.com/pywinauto/pywinauto
- الترخيص: BSD-3-Clause (تم حفظ LICENSE)
- لقطة المصدر: `master` عند tree `46b1b0ae8b6cc1a5cb066ada7f88e44677231a47`
- تاريخ المراجعة: 2026-12-05
- الحالة: مرجع فقط؛ غير موصول بـ runtime وغير مختبر داخل LUNA.

## ما تم حفظه
- `source/README.md`
- `source/LICENSE`
- `source/pywinauto/application.py`
- `source/pywinauto/findwindows.py`
- `source/pywinauto/base_wrapper.py`
- `source/pywinauto/controls/uiawrapper.py`

## القيمة المحتملة لـ LUNA
يوفر أساسًا ناضجًا للتعامل مع نوافذ Windows وعناصر UI Automation بالاعتماد على أسماء العناصر وخصائصها بدل الإحداثيات وحدها. الملفات المختارة تغطي الاتصال بالتطبيقات، اكتشاف النوافذ، واجهة عناصر التحكم، والتعامل مع UIA.

## ملاحظات دمج
هذه ملفات أساسية من مكتبة أكبر وليست حزمة مكتفية بذاتها؛ لا يكفي نسخها لتشغيل pywinauto. يلزم جلب/إدارة اعتمادياتها وفق ترخيص BSD-3-Clause، ثم بناء طبقة تكامل واختبارات على Windows. لا تُشغّل أي أتمتة على جهاز المستخدم دون موافقة وحدود صلاحيات.
