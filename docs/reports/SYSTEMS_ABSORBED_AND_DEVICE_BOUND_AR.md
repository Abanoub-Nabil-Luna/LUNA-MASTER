# الأنظمة المستوعبة والمحجوبة على الجهاز — خريطة الإغلاق الصادقة

> **بند النطاق**: هذا الملف توثيق فقط. لا يرفع أي حالة في `data/catalogs/LOKY_SYSTEMS_60_AUDIT_AR.json`،
> ولا يغيّر `verified` أو `runtime_connected` — وفق سياسة السجل نفسها: لا رفع بقبول حي موثق على Windows.
> يكمل `SYSTEMS_OUT_OF_ENVIRONMENT_SCOPE_AR.md` (PR #426 — الأنظمة 36/47/54) ويغطي ما تبقى من الستين.

## 1) أنظمة نطاقها مستوعب في أنظمة أخرى (7) — «لا تطوير مستقل»

سجل التدقيق نفسه يقرر: أي عمل جديد يتم داخل النظام المستوعب. اكتمال هذه الأنظمة = اكتمال مستوعبها:

| # | النظام | المستوعب | وحدات التنفيذ القائمة | الاختبارات القائمة |
|---|---|---|---|---|
| 20 | finance_management | علوم البيانات #16 | modules/core/features/loky_finance_vault.py | tests/test_finance_vault.py |
| 23 | digital_simulation | محاكي القرار #39 | modules/core/features/loky_decision_simulator.py، modules/core/agents/loky_cognition.py | tests/test_batch4_systems.py |
| 31 | life_os | الوحدات المشار إليها | modules/core/features/loky_life_os.py | tests/test_life_os.py |
| 32 | social_intelligence | العقل المركزي #2 | modules/core/loky_social_engine.py، modules/core/loky_emotional_intelligence.py | tests/test_social_engine.py، tests/test_social_notify_avatars.py |
| 33 | creative_intelligence | العقل المركزي #2 | modules/core/features/loky_creative_intelligence.py | tests/test_creative_intelligence.py |
| 38 | time_intelligence | الوحدات المشار إليها | modules/core/features/loky_time_intelligence.py | tests/test_time_intelligence.py |
| 44 | personal_coach | التطور والتخصيص #10 | modules/core/features/loky_personal_coach.py | tests/test_personal_coach.py |

**معيار القبول الموحد**: اختبارات المستوعب تمر على جهاز Windows + أي تحديث حالة يُكتب في مدخل المستوعب لا هنا.

## 2) أنظمة تنفيذها مكتمل والباقي اختبار جهاز حقيقي (4)

التنفيذ والاختبارات موجودة؛ ما يمنع رفع الحالة هو التشغيل الحي الموثق على Windows فقط:

### #12 hardware_intelligence — قراءات المستشعرات والحرارة
- الدليل الحالي: `modules/core/luna_system_diagnostics.py` + `tests/test_luna_system_diagnostics.py`.
- أداة القبول (PR سكريبتات الأنظمة 12/13/27): `python scripts/device_acceptance_12_13_27.py --systems 12`
  — تسجل قراءات CPU/ذاكرة/قرص حية، والحرارة إن وفرها الجهاز؛ غياب الحرارة يوثَّق قيدًا للمنصة لا فشلًا.
- بعد التشغيل: أرفق `artifacts/device-acceptance/device-acceptance-12-13-27.json` في وصف PR تحديث السجل.

### #13 network_intelligence — الواجهات ومسبار TCP خلف موافقة الشبكة
- الدليل الحالي: `luna_system_diagnostics.py` (واجهات قراءة فقط: بلا IP/MAC بتصميم) + `luna_capability_runtime.py`.
- أداة القبول: `python scripts/device_acceptance_12_13_27.py --systems 13` (أضف `--skip-probe` لبيئة بلا إنترنت).
- يتحقق السكريبت من عقد الخصوصية (لا مفاتيح عناوين) ويوثق مسبار TCP واحدًا بزمنه/استثناءه.
- ممنوع حسب السجل: إضافة فحص منافذ أو مسح شبكة — السكريبت لا يفعل ذلك.

### #27 computer_vision — الكاميرا بطلب صريح فقط
- الدليل الحالي: بوابات الأمر في `main.py` (أوامر «حلل بالكاميرا/افحص بالكاميرا» + مهارة
  `camera_recognition` + وضع الخصوصية الخاص + إيقاف الطوارئ) واختباراتها.
- أداة القبول: `python scripts/device_acceptance_12_13_27.py --systems 27` — تتحقق من البوابات الأربع
  في الكود وتطبع قائمة التشغيل الحي اليدوي (السكريبت لا يفتح الكاميرا بنفسه عمدًا).

### #60 self_awareness_dashboard — لوحة موصولة بجلسة حية
- الدليل الحالي: `register_runtime` + وقت التشغيل + آخر أخطاء السجل الموحد، منفذ ومختبر في الكود.
- أداة القبول (مدموجة من PR #404): `python scripts/device_acceptance_60.py --systems 60`.

## 3) يتطلب إعدادًا خارجيًا (1)

### #28 local_ai_infrastructure — needs_setup
- التنفيذ قائم والقبول محجوب على: توفر محرك استدلال محلي (مكتبة/نموذج) على الجهاز.
- قائمة القبول: تثبيت المحرك المختار، تحميل نموذج محلي، تشغيل اختبارات البنية بلا مفتاح،
  ثم اختبار استدلال فعلي موثق بالزمن والحجم — قبل أي رفع حالة.

## 4) خريطة الستين بعد هذه الدفعة

| الفئة | الأنظمة | ما تبقى |
|---|---|---|
| مدموجة PRs كود + اختبارات (بانتظار دمج أو مدموجة) | 1،2،3،5،6،7،9،10،16،18،21،24،25،26،29،39،49،52 | دمج + قبول جهاز حيث يلزم |
| مستوعبة (هذا الملف §1) | 20،23،31،32،33،38،44 | قبول المستوعب فقط |
| اختبار جهاز (هذا الملف §2) | 4،8،11،12،13،27،60 | تشغيل سكريبتات القبول بيد المستخدم |
| خارج نطاق البيئة (#426) | 36،47،54 | توثيق مكتمل |
| needs_setup (هذا الملف §3) | 28 | إعداد خارجي ثم قبول |
| deprecated في السجل | 14،15،17،19،34،35،37،40،41،42،43،45،46،48،50،51،53،55،56،57،58،59 | لا شيء — مغلقة بقرار موثق مع بديل |

**الخلاصة**: بعد دمج PRs الكود المفتوحة، كل ما يفصل الستين عن «مكتمل ومُتحقق» هو تشغيل أدلة القبول
على جهاز Windows بيد المستخدم وتحديث السجل بالأدلة — لا يوجد كود ناقص موثق لأي نظام من الستين.
