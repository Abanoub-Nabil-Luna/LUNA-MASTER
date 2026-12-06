# OpenHands Software Agent SDK — ملفات مرجعية

**المصدر:** https://github.com/OpenHands/software-agent-sdk  
**الفرع:** `main`  
**الالتزام المثبّت:** `9d2938b70f3b5c71c1d894882dbaa039f08c80af`  
**الترخيص:** MIT؛ النص الأصلي في `THIRD_PARTY_LICENSE.txt`.

## الملفات التي نُقلت

نُقلت 29 وحدة/ملفًا أصليًا مختارًا مع الحفاظ على بنية المصدر داخل `source/`:

- **Workspace SDK:** العقد الأساسي، التنفيذ المحلي، نماذج النتائج، مستودعات Git، Factory، والاتصال بالـRemote Workspace.
- **العزل والتنفيذ:** Docker runtime، registry للحاويات لكل محادثة، provisioning، proxy، mediation، التخزين وإدارة runtime.
- **الجلسات والواجهات:** بروتوكول الجلسة ومسارات workspace/runtime.
- **أمثلة:** Docker sandbox، API sandbox، وApptainer، مع مثال النشر.
- **البيئة:** ملفات pyproject الخاصة بالمستودع وحزمتَي SDK وAgent Server.

## الحدود

هذه نسخة مصدرية مرجعية فقط، وليست دمجًا في تشغيل VEIO/LUNA. لم تتم إضافة اعتماديات إلى المشروع، ولم يتم تشغيل أي ملف منقول.

ملفات upstream تفصح عن `requires-python >=3.12`. كما أن Agent Server يعتمد على Docker وFastAPI وحزم خادم إضافية؛ لذلك لا يجوز نسخ وحداته مباشرة إلى تشغيل VEIO قبل مراجعة التوافق والعزل والصلاحيات. وظائف Docker والـproxy وإدارة credentials تحتاج تدقيقًا أمنيًا مستقلًا.

استخدم هذه الملفات للمراجعة والتكييف فقط. المجلد السابق `imported/openhands/` الخاص بمهارات التطوير يبقى كما هو ولم يتم استبداله.
