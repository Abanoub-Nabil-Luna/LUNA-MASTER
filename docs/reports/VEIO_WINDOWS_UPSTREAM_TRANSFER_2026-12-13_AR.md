# تقرير نقل مراجع Windows إلى VEIO — 13 ديسمبر 2026

## ما نُقل في هذه الدفعة

- Microsoft UFO: 11 ملف مصدر محدد + LICENSE + ملفي provenance/manifest.
- Windows-MCP: 10 ملفات مصدر محدد + LICENSE + نسخة pyproject لأغراض المرجع + ملفي provenance/manifest.
- LobsterAI: لم يُنسخ مجددًا؛ جرد المستودع يثبت وجود Desktop Companion وcommand safety وOffice package references ضمن `third_party/lobsterai` عند commit upstream المثبت هناك.
- تم تحديث `third_party/README.md` لتوضيح المصدر والترخيص وحدود الاستخدام.

## حدود التشغيل

كل ملفات UFO وWindows-MCP المنقولة تحت `third_party` مراجع فقط. لم تُضف إلى `requirements.txt` أو `pyproject.toml` ولم تُربط بالـruntime.
Windows-MCP upstream الحالي يتطلب Python >=3.14، وهذا لا يبرر ترقية بيئة VEIO تلقائيًا. أدوات النظام ذات الوصول المباشر لن تُفعل خارج بوابة صلاحيات VEIO.

## وجهات الدمج داخل VEIO

| المجال | ملفات VEIO المستهدفة | التغيير المقصود |
|---|---|---|
| Windows UIA | `modules/core/agents/loky_windows_uia.py` | دعم تفاعل محدود عبر UIA patterns مع تحقق نافذة/عنصر/موافقة |
| Computer Use | `modules/core/agents/loky_computer_agent.py` | توحيد رؤية الشاشة + UIA، مع إبقاء حدود الخطورة والموافقة |
| Sessions | `modules/core/agents/loky_control_sessions.py` | ربط جلسات التحكم وحالة العنصر وإعادة التحقق |
| Office | `modules/core/integrations/loky_office_package.py`, `modules/core/features/loky_document_tools.py` | إثراء التحقق الآمن وعمليات Office؛ دون نسخ محركات متوازية |
| Desktop Companion | `modules/ui/` و`modules/avatar3d/` | نقل السلوك والأفكار من LobsterAI إلى Qt/PySide، وليس Electron/React files |

## ما لم يُحسم في هذه الدفعة

- تشغيل اختبارات Windows UIA على Windows 10 الفعلي.
- اختبار Word/Excel/PowerPoint بوجود Office الفعلي.
- اختبار التكامل المرئي والأداء على Dell Latitude E7450.
- أي تعديل runtime يجب أن يأتي في دفعة مستقلة مع اختباراته، لا بمجرد نقل مصدر خارجي.
