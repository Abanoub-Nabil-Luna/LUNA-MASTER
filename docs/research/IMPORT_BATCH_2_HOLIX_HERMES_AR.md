# دفعة استيراد مراجع Holix وHermes إلى LUNA MASTER

التاريخ: 2026-12-05

## النتيجة
تم حفظ **19 ملفًا** من مصدرين مفتوحي المصدر داخل مجلدات مرجعية منفصلة. الملفات غير مفعّلة في التشغيل؛ الهدف إتاحتها للمراجعة والتكييف دون كسر واجهات LUNA أو تشغيل أوامر غير موجودة.

## المصدر الأول: Holix
المستودع: https://github.com/javded-itres/Holix
الترخيص: MIT — محفوظ في `docs/research/imported/holix/THIRD_PARTY_LICENSE.txt`.

### مهارات مرجعية (6)
- `skills/holix-subagents.SKILL.md` — دورة حياة الوكلاء الفرعيين، المتابعة، الأسئلة والموافقات.
- `skills/holix-sdd-propose.SKILL.md` — التطوير القائم على المواصفات، بوابة فهم الطلب، وتقسيم المهام.
- `skills/holix-self-diagnose.SKILL.md` — فحص ذاتي مستقل للجلسة والتحقق من صدق الادعاءات.
- `skills/web-researcher.SKILL.md` — تفويض البحث على الويب.
- `skills/holix-cron.SKILL.md` — الجدولة الدورية وإدارة التشغيل والسجل.
- `skills/holix-extensions.SKILL.md` — الإضافات، الصلاحيات، الإيقاف والعزل.

### ملفات مصدر مرجعية (6)
- `source/core__cron__scheduler.py` — حلقة جدولة المهام.
- `source/core__cron__store.py` و`source/core__cron__models.py` — تخزين المهام ونموذج بياناتها.
- `source/core__mcp__validate.py` — التحقق من مسارات MCP ورسائل الأخطاء.
- `source/core__security__permissions.py` — صلاحيات API وقوائم الملفات الشخصية المسموحة.
- `source/core__skills__dedup.py` — اكتشاف المهارات المتشابهة.

ملاحظة: تخزين Holix يستخدم كتابة JSON مباشرة؛ لا تستبدل مخزن LUNA الذري به دون تحسين واختبارات.

## المصدر الثاني: Hermes Agent
المستودع الرسمي: https://github.com/NousResearch/hermes-agent
الترخيص: MIT — محفوظ في `docs/research/imported/hermes-agent/THIRD_PARTY_LICENSE.txt`.

### ملفات مصدر مرجعية (3)
- `source/periodic_scheduler.py` — مجدول دوري بخيط مركزي، heap، إلغاء، ومنع تداخل callback نفسه.
- `source/subagent_lifecycle.py` — عقود حالة الوكيل الفرعي ونتيجته وإلغائه وحدود البيانات.
- `source/skill_bundles.py` — تجميع عدة مهارات تحت أمر واحد مع cache مبني على بصمة المحتوى.

لم يُنسخ `skill_preprocessing.py` لأنه يدعم تنفيذ أوامر shell مضمنة داخل نص المهارة؛ هذا يحتاج تصميم عزل وموافقة أمنية منفصلة.

## حدود الاستيراد
- الملفات محفوظة تحت `docs/research/imported/` كمراجع فقط، وليست وحدات تشغيل أو مهارات نشطة.
- لا يوجد استبدال لأي ملف حالي في LUNA.
- لم تُنقل أسرار أو إعدادات شخصية أو قواعد بيانات.
- يجب فحص الاعتماديات وتكييف الواجهات وإضافة اختبارات قبل نقل أي ملف إلى مسار التشغيل.
- احتُفظ بتراخيص المصدر ونسب الملفات إلى مستودعاتها الأصلية.

## دفعات Git
- Holix skills: https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/commit/ea9d59df3cee36247020b9df366c1809e851beb7
- Holix cron/extensions: https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/commit/60a6f139dc9c53e5ead05a094f6e2f9c70df1148
- Hermes source references: https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/commit/98a49e0f09197a3534b718ce3c10ed68b9002057
- Holix source references: https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/commit/a9edaa31bc011e61a86baf5a829a0fe787dfcce1

## التحقق
تم التحقق من وجود الملفات الـ19 على `main` عند commit `a9edaa31bc011e61a86baf5a829a0fe787dfcce1`. فحص GitHub Actions بدأ، لكنه كان لا يزال قيد التشغيل وقت إعداد التقرير؛ لا يُسجَّل نجاح اختبارات قبل ظهور نتيجة نهائية.

## المصدر الثالث: OpenHands (إضافة لاحقة)

المستودع: https://github.com/OpenHands/OpenHands
الترخيص: MIT — محفوظ في `docs/research/imported/openhands/THIRD_PARTY_LICENSE.txt`.

تم حفظ 5 مهارات مرجعية خاصة بتطوير التطبيق:
- Electron desktop architecture.
- End-to-end testing.
- Frontend/API contract discipline.
- Frontend development workflow.
- Local-stack runtime verification.

المسارات: `docs/research/imported/openhands/skills/`.
هذه إرشادات تطوير وليست قدرات تشغيل للمساعد؛ لم تُفعّل تلقائيًا.

Commit: https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/commit/64aaeebe1938c13a7f0f8e18546b7d1289ad0d8c

إجمالي الملفات المرجعية المنقولة حتى الآن: **26 ملفًا** (Holix + Hermes + OpenHands)، بخلاف مجلدات التنظيم.

## المصدر الرابع: Aider

المستودع: https://github.com/Aider-AI/aider
الترخيص: Apache-2.0 — محفوظ في `docs/research/imported/aider/THIRD_PARTY_LICENSE.txt`.

تم حفظ 4 ملفات مصدر مرجعية:
- `source/repomap.py` — بناء خريطة بنيوية للمستودع باستخدام tree-sitter وتحديد الملفات/الرموز المهمة ضمن ميزانية tokens.
- `source/linter.py` — تشغيل أدوات lint حسب اللغة وتجميع التشخيصات.
- `source/architect_coder.py` و`source/architect_prompts.py` — فصل مرحلة التخطيط المعماري عن مرحلة التحرير، مع طلب موافقة قبل تعديل الملفات.

هذه الملفات تعتمد على بنية Aider ومكتباته، لذلك لم تُفعّل في LUNA.

Commit: https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/commit/d7d36b46bba2406de297aa13a07d8a1944607b28

إجمالي الملفات المرجعية المنقولة: **32 ملفًا** من Holix وHermes وOpenHands وAider.

## استكمال الدفعة: نقل مراجع التنفيذ المتقدمة (5 ديسمبر 2026)

بعد التقرير الأول، تم استكمال نسخ ملفات مرجعية إضافية من نفس المستودعات:

### Hermes Agent
تمت إضافة وحدات دورة حياة الوكلاء الخلفيين واستعادة المهام والتشغيل على دفعات والتقدم والسجلات والنتائج والتنقيح الآمن وسجل الوكلاء ومساحات العمل، إضافة إلى ملفات مراقبة الجدولة والذاكرة وطبقات إدارة الذاكرة.
كما أضيفت وحدات child-run وconfig وprefix-gate وmemory-manager وcaller-scope وتهيئة مزود الذاكرة.
المسار: `docs/research/imported/hermes-agent/source/`.
آخر Commit لهذه الدفعة: https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/commit/fda5634ffa3c8195220bbfc3940d6d45c5d2b9e8

### Holix
تمت إضافة وحدات تنفيذ الوكلاء الفرعيين (manager/orchestrator/supervisor/spawn/store/registry/communication/interaction وغيرها)، ووحدات تعلم المهارات وتوليدها وتحسينها ومراجعة جودتها، وأجزاء إضافية من محرك الجدولة.
ثم أضيفت وحدات الذاكرة الحلقية والدلالية والإجرائية والاستراتيجية، والمراجعة والتلخيص والبحث والجلب طويل الأمد وواجهات المتجهات وخزنة الذاكرة المشفرة.
المسار: `docs/research/imported/holix/source/`.
Commits:
- https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/commit/dc9ee140e7085695f9ddea4afe677d2738f24186
- https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/commit/bcffa5de1ba4c86fb3f03cc138ea794fdc81cad7

### إجمالي الملفات
العدد السابق البالغ 32 ملفًا كان صحيحًا عند إعداد التقرير الأول. بعد الاستكمال، أصبح العدد **116 ملفًا مرجعيًا** في مجلدات `docs/research/imported/` على `main`، ويشمل ملفات المصدر والمهارات وملفات README والتراخيص.

### حدود التحقق
تم التحقق من وجود الملفات على الشجرة الحالية. هذه عمليات حفظ مرجعي وليست دمجًا في runtime؛ لم يتم الادعاء بأن ميزات الوكلاء أو الذاكرة أو الجدولة أصبحت فعالة. فحص GitHub Actions للـcommit الأخير كان قيد الانتظار عند آخر استعلام، لذلك لا توجد نتيجة نجاح مؤكدة بعد.


## دفعة Windows desktop automation — 2026-12-05

- Windows-MCP (MIT): 8 ملفات مرجعية، منها LICENSE وREADME وSECURITY وملفات الموافقة/الاسترداد/لقطة الشاشة/المصادقة. المصدر: https://github.com/CursorTouch/Windows-MCP — tree: `c00d2fa442750e8e109a8d27ba224624d2324391`.
- pywinauto (BSD-3-Clause): 6 ملفات مرجعية، منها LICENSE وREADME وواجهات Application/FindWindows/BaseWrapper/UIAWrapper. المصدر: https://github.com/pywinauto/pywinauto — tree: `46b1b0ae8b6cc1a5cb066ada7f88e44677231a47`.
- الإجمالي المضاف في هذه الدفعة: 14 ملفًا مرجعيًا، مع ملفي README إضافيين للتوثيق.
- الملفات محفوظة تحت `docs/research/imported/` ولا تُعد ميزات مفعلة أو اجتازت اختبارات LUNA.
- تحذير مهم: Windows-MCP يتفاعل مباشرة مع نظام Windows بصلاحيات المستخدم؛ يلزم sandbox/VM، موافقة قبل الأفعال المؤثرة، least privilege، وسجل تدقيق قبل أي دمج تشغيلي.
