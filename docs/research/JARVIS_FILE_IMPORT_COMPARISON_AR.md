# مقارنة ملفات JARVIS بمشروع LUNA MASTER ونتيجة النقل

تاريخ المراجعة: 2026-12-05
المستودع المستهدف: https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER
الفرع المستهدف: main

## النتيجة التنفيذية

تم اختيار تكامل Google Calendar من مشروع Gladiator07/JARVIS لأنه يوفر قدرة عملية لم يظهر لها تكامل فعلي في وحدات LUNA الحالية. نُقلت الوظيفة إلى محول مستقل، مع إعادة كتابة تخزين OAuth وإضافة موافقة مركزية واختبارات. لم يتم نسخ ملفات بقية المشاريع عندما كانت أضعف أو مكررة أو غير متوافقة أو مقيدة بترخيص يمنع الاستخدام المقصود.

## الملف الذي تم نقله وتكييفه

| المصدر | ملف المصدر | ملف LUNA الناتج | ما تم الاحتفاظ به |
|---|---|---|---|
| Gladiator07/JARVIS | Jarvis/features/google_calendar.py | modules/core/luna_google_calendar.py | مصادقة Google Calendar Desktop OAuth، قراءة أحداث التقويم، والفترة الزمنية وترتيب الأحداث |

### تغييرات الأمان والتوافق التي أُجريت أثناء النقل

- تم حذف تخزين الاعتمادات باستخدام pickle بالكامل؛ الملف الأصلي كان يحمّل token.pickle باستخدام pickle.load.
- تم استخدام تنسيق Google OAuth JSON الرسمي بدلًا من pickle.
- تم حصر OAuth scope في https://www.googleapis.com/auth/calendar.readonly.
- لا توجد دوال لإنشاء أو تعديل أو حذف أحداث التقويم.
- القراءة مقصورة على التقويم الأساسي primary.
- كل طلب قراءة يمر بموافقة المستخدم وبوابة صلاحيات الشبكة، ومربوط بعملية events.list:primary.
- تُرفض التواريخ التي لا تحتوي على منطقة زمنية، والفترات العكسية أو الأطول من 366 يومًا.
- يتم حفظ رمز التحديث خارج مجلد المشروع افتراضيًا، مع صلاحيات ملف محدودة على أنظمة POSIX، وإضافة اسمه إلى .gitignore.
- لا تتم أي مصادقة أو عملية شبكة عند بدء LUNA أو عند عرض حالة التكامل.
- أضيفت اختبارات دون الحاجة إلى حساب Google أو طلبات شبكة حقيقية.

### الملفات الداعمة التي أضيفت أو عُدلت في LUNA

| المسار | التغيير |
|---|---|
| modules/core/luna_google_calendar.py | محول Google Calendar الآمن |
| modules/core/luna_integrations.py | أدوات التقويم وحالة الإعداد وربط المحول |
| modules/core/loky_agent_loop.py | موافقة شبكة محددة لقراءة أحداث التقويم |
| requirements-optional.txt | اعتماديات Google OAuth وCalendar API الاختيارية |
| .env.example | إعداد مسار OAuth وملف رمز الوصول |
| .gitignore | استبعاد ملف رمز Google |
| tests/test_google_calendar_integration.py | اختبارات النطاق، التواريخ، الصلاحيات، وظهور الأدوات |
| THIRD_PARTY_LICENSES/Gladiator07-JARVIS-MIT.txt | الاحتفاظ بنص MIT الأصلي |
| docs/research/JARVIS_FILE_IMPORT_COMPARISON_AR.md | توثيق المقارنة ومصدر النقل |

الأداة متاحة من IntegrationHub.tool_specs()، وهي نفس نقطة تجميع أدوات LUNA الحالية في main.py؛ لذلك لا تحتاج إلى محرك أدوات أو وكيل جديد.

## مقارنة الملفات التي فُحصت ولم تُنقل

| المشروع | الملفات المفحوصة | مقارنة LUNA | القرار |
|---|---|---|---|
| sukeesh/Jarvis | jarviscli/PluginManager.py وjarviscli/plugin.py | نظام إضافات ديناميكي قديم ويحمّل وحدات Python مباشرة؛ LUNA لديها ToolAgent وSkillRegistry بحدود أمان أوضح | عدم النقل |
| sukeesh/Jarvis | jarviscli/packages/memory/memory.py | تخزين JSON مباشر مع كتابة غير ذرية وحذف شامل؛ LUNA لديها AtomicJSONStore وUnifiedMemoryStore واسترجاع هجين | عدم النقل |
| sukeesh/Jarvis | jarviscli/plugins/reminder.py | ملف CLI كبير يعتمد على واجهات pick وواجهات تخزين Jarvis الخاصة؛ غير قابل للإضافة كملف مستقل إلى LUNA | عدم النقل |
| sukeesh/Jarvis | jarviscli/plugins/event_timer.py | مؤقت نصي بسيط؛ لا يقدم محرك جدولة أو استمرارية أقوى من أنظمة المهام الحالية | عدم النقل |
| Gladiator07/JARVIS | Jarvis/features/system_stats.py | يعتمد على psutil لكن يستدعي sensors_battery دون معالجة غياب البطارية | عدم النقل |
| Gladiator07/JARVIS | Jarvis/features/send_email.py | SMTP مباشر يتلقى كلمة مرور المرسل، دون بوابة موافقة أو إدارة أسرار مناسبة | عدم النقل |
| Avinashb722/jarvis-ai-assistant | engine/ai_fallback_system.py | تسلسل Groq ثم Gemini مع طباعة الأخطاء؛ أقل مرونة وأمانًا من Model Router الحالي في LUNA | عدم النقل |
| Avinashb722/jarvis-ai-assistant | engine/system_monitor.py | يتضمن تقديرًا تخمينيًا لحرارة المعالج وقيمًا ثابتة عند الفشل؛ لا يصلح كمصدر موثوق للمراقبة | عدم النقل |
| Avinashb722/jarvis-ai-assistant | engine/voice_advanced_ai.py | ملف ضخم يجمع عددًا كبيرًا من الوظائف والاعتماديات في وحدة واحدة؛ لا يصلح للنقل الجزئي دون إعادة بناء واسعة | عدم النقل |
| Avinashb722/jarvis-ai-assistant | engine/voice_gender_control.py | تخمين جنس الصوت من أسماء النظام أو ترتيب الأصوات؛ غير موثوق مقارنة بانتقاء الأصوات الصريح في LUNA | عدم النقل |
| AnubhavChaturvedi-GitHub/jarvis-ai-assistant | Automation/* وBrain/* | ترخيص LICENSE الفعلي هو GPL-3.0 رغم شارة MIT في README، كما أن وظائف كثيرة تتداخل مع أدوات LUNA | عدم النقل |
| isair/jarvis | src/jarvis/listening/* وsrc/jarvis/memory/* وsrc/jarvis/reply/* | وجدنا أفكارًا قوية في transcript المؤقت والذاكرة الرسومية والسياق المستمر | عدم النقل؛ ترخيص المستودع مخصص للاستخدام غير التجاري فقط ويتطلب ترخيصًا منفصلًا للاستخدام التجاري |
| hasnain-amir/eden | README.md والوثائق | المستودع في مرحلة مبكرة ويذكر أن التطبيق القابل للتثبيت غير متاح؛ لم نجد ملفات تنفيذية جاهزة | لا توجد ملفات للتطبيق |

## التراخيص التي تمت مراجعتها

- Gladiator07/JARVIS: MIT. تم حفظ نص الترخيص في THIRD_PARTY_LICENSES/Gladiator07-JARVIS-MIT.txt.
- sukeesh/Jarvis: MIT؛ عدم النقل قرار توافق وجودة، وليس منعًا ترخيصيًا.
- Avinashb722/jarvis-ai-assistant: MIT؛ عدم النقل بسبب جودة الملفات وتداخل وظائفها.
- AnubhavChaturvedi-GitHub/jarvis-ai-assistant: ملف LICENSE الفعلي GPL-3.0؛ شارة README لا تغيّر الترخيص الفعلي.
- isair/jarvis: ترخيص مخصص غير تجاري؛ يمنع إعادة الاستخدام التجاري دون إذن/ترخيص مستقل.

## إعداد Google Calendar بعد الدمج

1. أنشئ OAuth Client من نوع Desktop App في Google Cloud Console وفعّل Google Calendar API.
2. ضع مسار ملف JSON الذي نزّلته في LUNA_GOOGLE_OAUTH_CLIENT_FILE داخل .env.
3. ثبّت الاعتماديات الاختيارية باستخدام python -m pip install -r requirements.txt -r requirements-optional.txt.
4. من مركز التكاملات اختبر Google Calendar أو اطلب من LUNA عرض المواعيد القادمة. اختبار الاتصال يطلب موافقة الشبكة أولًا، ثم يفتح Google صفحة الموافقة عند الحاجة لأول مرة.
5. رمز الوصول المحلي لا يُرفع إلى GitHub، ويمكن تغيير موضعه من LUNA_GOOGLE_TOKEN_FILE.

## حدود هذا الدمج

التكامل يقرأ الأحداث فقط من التقويم الأساسي. لا يرسل دعوات، ولا يضيف أحداثًا، ولا يغيرها أو يحذفها، ولا يقرأ Gmail أو جهات الاتصال. نجاح الاختبارات الآلية لا يعوض اختبار OAuth على حساب Google فعلي.
