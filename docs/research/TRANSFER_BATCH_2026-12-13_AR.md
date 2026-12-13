# دفعة نقل وتكامل المصادر — 13 ديسمبر 2026

**المستودع:** Abanoub-Nabil-Luna/LUNA-MASTER  
**الفرع:** main  
**الهدف:** نقل ما ينقص VEIO/LUNA فقط، وعدم تكرار snapshots الموجودة أو تشغيل أطر خارجية كاملة إلى جانب النواة الحالية.

## ما تم تأكيد وجوده مسبقًا — لا يُنسخ مرة ثانية

المصادر التالية موجودة بالفعل داخل المستودع كنسخ مرجعية أو مقتطفات مثبتة، وبعضها لديه Adapter VEIO-native:

- Browser Use: `third_party/browser-use/` وAdapter في `modules/core/agents/loky_browser_agent.py`.
- OpenEidon: `third_party/openeidon/` — مرجع فقط، لا يشغّل Runtime مستقلاً.
- LobsterAI: `third_party/lobsterai/` — 480 ملفاً مختاراً، وليس تطبيق Android/iOS كاملاً.
- UFO²: `third_party/ufo-reference/` — مراجع UIA/Office، لا يستبدل بوابة VEIO.
- Windows-MCP: `third_party/windows-mcp-reference/` — مرجع فقط؛ لا تشغيل Runtime الأصلي.
- OpenClaw: `docs/research/imported/openclaw/` — وثائق pairing/scopes/protocol ومقتطفات محددة.
- Stagehand: `third_party/stagehand-reference/` — أنماط observe/act/extract.
- QwenCleo-ASR وVoiceTuT-TTS: موجودان كخيارين اختياريين.
- LiveKit وPipecat: sidecars اختيارية موصولة ببوابة LUNA.
- Mem0 وGraphiti وDocling وMarkItDown وDuckDB وMCP Python SDK وA2A Python: محولات أو مراجع موجودة؛ لا تضف نسخ Runtime موازية.

## تغيير تشغيلي أُضيف في هذه الدفعة

### حماية رابط الهاتف

- أضيف `modules/core/integrations/veio_link_transport.py` لتوحيد قرار النقل.
- الافتراضي الآن loopback-only عند غياب شهادة TLS؛ لا يستمع خادم الهاتف على كل واجهات الشبكة بلا تشفير.
- يسمح TLS عبر `VEIO_LINK_TLS_CERTFILE` و`VEIO_LINK_TLS_KEYFILE`، مع حد أدنى TLS 1.2 وALPN HTTP/1.1.
- إعداد `VEIO_LINK_HOST=0.0.0.0` يفتح الاستماع العام فقط مع TLS، أو مع opt-in صريح `VEIO_LINK_ALLOW_INSECURE_LAN=1`.
- HTTP غير المشفر مع opt-in يقيّد العملاء إلى loopback أو IPv4 private RFC1918؛ تُرفض عناوين Tailscale 100.64/10 والعناوين العامة.
- يمكن ضبط `VEIO_LINK_PUBLIC_HOST` لاسم مضيف يطابق الشهادة؛ لا يُعلن عنوان Tailscale غير مضمون التطابق مع الشهادة تلقائياً.
- تُضاف رؤوس أمان HTTP وHSTS عند HTTPS.
- يتم رفض إنشاء كود pairing عندما يكون الخادم loopback افتراضياً وغير قابل للوصول من الهاتف؛ وتظهر للمستخدم رسالة الإعداد بدلاً من إعطائه QR غير قابل للاستخدام.
- احتُفظ بمسارات API الحالية /v1 حتى لا تُكسر تطبيقات الربط القديمة، مع إضافة scheme واسم VEIO إلى بيانات QR.

## إعداد آمن أولي

ضع شهادة صالحة ومفتاحها في مسارين خارج Git، ثم في بيئة تشغيل VEIO:

```powershell
$env:VEIO_LINK_HOST = "0.0.0.0"
$env:VEIO_LINK_TLS_CERTFILE = "C:\VEIO\certs\veio-link.crt"
$env:VEIO_LINK_TLS_KEYFILE = "C:\VEIO\certs\veio-link.key"
$env:VEIO_LINK_PUBLIC_HOST = "veio.example.com"
```

يجب أن يكون اسم المضيف (ويُفضّل اسم Tailscale/MagicDNS عند الوصول البعيد) موجوداً في SAN للشهادة وأن يثق الهاتف في جهة إصدارها. خادم VEIO ما زال يقيّد الأقران إلى الشبكة المحلية/شبكة Tailscale؛ لا تفتح المنفذ مباشرة للإنترنت ولا تضف سماحاً عاماً. لا تستخدم شهادة ذاتية التوقيع دون تثبيت CA موثوق/إعداد pinning في عميل الهاتف.

للتطوير المؤقت على شبكة منزلية خاصة فقط:

```powershell
$env:VEIO_LINK_ALLOW_INSECURE_LAN = "1"
$env:VEIO_LINK_HOST = "0.0.0.0"
```

هذا الخيار غير مناسب للإنترنت أو Tailscale أو شبكة عامة، ولا يُفعّل افتراضياً. للوصول البعيد استخدم Tailscale مع TLS واسم MagicDNS مطابق للشهادة.

## ما لم يتم نقله إلى Runtime في هذه الدفعة

1. تطبيق Android/iOS الأصلي: ملفات LobsterAI المرجعية موجودة تحت `docs/research/imported/lobsterai-mobile/`، لكن تحويلها إلى عميل VEIO أصلي يتطلب إزالة هوية Youdao وخدماتهم وكتابة عميل VEIO واختبارات دورة حياة Android/iOS؛ لم ننقل الشفرة كما هي إلى تطبيق منتج.
2. OpenClaw Gateway كاملاً: لم يُنسخ؛ نستخدم نموذج الاقتران والنطاقات والبروتوكول فقط.
3. Microsoft UFO² وQwen Open Computer Use: لم يُنسخا كـRuntime؛ نستخدم الأنماط والاختبارات لبناء محول Windows أصلي يمر عبر Luna Gate.
4. GPT Researcher: لم يُنسخ Runtime؛ المطلوب Workflow أصلي يستعمل أدوات VEIO الحالية والموافقات.
5. Mem0/Letta/Graphiti: لم تُضف قواعد بيانات أو Runtime موازية؛ المحولات الحالية تحتاج Benchmark تكاملي.
6. لا توجد دعوى باكتمال تشغيل Windows/Android/iOS أو اختبارات جهاز من هذه الدفعة.

## اختبارات هذه الدفعة

أضيف `tests/test_veio_link_transport.py` لتغطية النقل الافتراضي loopback-only، ورفض plaintext على العناوين العامة، واختيار TLS 1.2، وتقييد عملاء LAN غير المشفر. يلزم تشغيل مجموعة الاختبارات على Windows في بيئة المشروع قبل اعتبار هذا التغيير مُتحققاً منه على الجهاز.

## قاعدة النقل

لا ننقل مستودعاً كاملاً إلى `modules/` ولا نضيف اعتماديات ضخمة افتراضياً. ننقل ملفات المصدر المحددة فقط بعد فحص الترخيص والاعتماديات، ونبني Adapter مملوكاً لـVEIO، ونمرر كل التنفيذ عبر Luna Gate، ونضيف اختبارات للنجاح والرفض والفشل والاستعادة.


## إضافة بحث عميق VEIO-native

- أضيف `modules/core/loky_deep_research.py` مستلهماً أنماط query planning وreport review التي تمت مراجعتها في GPT Researcher.
- جرى توصيله كسير عمل داخل `WebIntelligence.research(deep=True)`؛ ولا يشغّل GPT Researcher Runtime أو مزودي بحث موازين.
- الخطة تحد الاستعلامات إلى 6 وتستخدم 3 عمليات بحث متوازية كحد أقصى، وتجمع النتائج وتزيل تكرار URL وتفضّل تنوع النطاقات.
- يقرأ حتى 8 صفحات افتراضياً، ويستخدم مقتطفات البحث فقط عند تعذر قراءة الصفحة ويكشف ذلك في حدود البحث.
- يطلب مراجعة فجوات الأدلة، وينفذ محاولة استكمال واحدة حتى 3 صفحات إضافية.
- تعليمات التوليف تلزم بإحالات مرقمة، وعدم اختراع تاريخ نشر أو تاريخ وقوع حدث، وتمييزهما، والتعامل مع محتوى الإنترنت كبيانات غير موثوقة.
- أضيفت اختبارات offline في `tests/test_luna_deep_research.py` تشمل التخطيط، إخفاء الأسرار، إزالة التكرار، التنوع، متابعة فجوات الأدلة، وفصل نتائج المصادر عن الاستنتاجات.
- لا توجد dependency جديدة؛ كل البحث والقراءة يمران عبر WebIntelligence الحالية وSSRF guard والبوابة المركزية.
- هذه دفعة كود مضافة، ولا تُعد اختبارات أو بحثاً مباشراً ناجحاً حتى تشغيل CI على بيئة يمكن قراءة سجلاتها.


## نطاقات صلاحيات الهاتف لكل جهاز — دفعة الاستكمال

- أضيفت صلاحيات موثقة لكل جهاز في `modules/core/integrations/loky_link.py`: `chat`, `history`, `memory:read`, `memory:write`, `pc:control`.
- الاقتران الجديد يمنح صلاحيات الشات والسجل والذاكرة فقط؛ `pc:control` لا يُمنح تلقائياً أبداً.
- مفتاح `pc_control` العام يظل مفتاح إيقاف/تشغيل رئيسياً، لكنه لا يمنح أي هاتف صلاحية PC بمفرده.
- تمت إضافة أمر سطح المكتب: `فعّل صلاحية التحكم للموبايل <اسم الجهاز>` لسماح جهاز محدد، و`وقف صلاحية التحكم للموبايل <اسم الجهاز>` لسحبها. يمكن استخدام ID الجهاز عند تكرار الأسماء.
- أضيف `GET /v1/device/permissions` لعرض صلاحيات الجهاز الحالي، وجرى حماية مسارات الذاكرة والشات والسجل والتحكم بنطاقات منفصلة.
- تُرحّل الأجهزة القديمة تلقائياً إلى الصلاحيات السابقة المتوافقة (شات/سجل/ذاكرة)، ولا تُرحّل أبداً إلى `pc:control`.
- صار `LinkManager.pc_action` يتطلب هوية جهاز مرتبطة ويفحص النطاق الفردي قبل استدعاء PcRemote.
- أضيفت اختبارات offline لتعدد الأجهزة، ومنع منح PC تلقائياً، وسحب الصلاحية، وترحيل الأجهزة القديمة، ورفض الأسماء المكررة. لم يُعلن نجاحها قبل تشغيل CI.
- ما زالت حماية replay على مستوى التطبيق (توقيع الطلبات وnonce/sequence) وتقسيم PC إلى صلاحيات أدق واختبار تطبيق هاتف حقيقي مراحل لاحقة.

## عميل VEIO Android الأصلي — دفعة MVP

أُنشئ مشروع Android مستقل داخل `apps/android/` باسم الحزمة `com.veio.companion`، بهوية VEIO وLUNA، وليس نسخة من LobsterAI.

**الملفات الأساسية:**
- `apps/android/settings.gradle.kts`, `build.gradle.kts`, `gradle.properties`, و`gradle/wrapper/*`.
- `app/build.gradle.kts`, `app/src/main/AndroidManifest.xml`, `res/xml/network_security_config.xml`.
- `MainActivity.kt`: واجهة Compose داكنة أولية بها شاشة اقتران، محادثة، تبويب الكمبيوتر، حالة الجهاز والصلاحيات، وفصل الجهاز.
- `VeioApiClient.kt`: API client للـpairing والشات والسجل والصلاحيات وحالة PC والتحكم السريع وفصل الجهاز.
- `TokenVault.kt`: تشفير bearer token باستخدام AES/GCM مع مفتاح Android Keystore.
- `EndpointValidator.kt`: يسمح بأصل HTTPS فقط ويرفض HTTP وبيانات الدخول والمسارات.
- `EndpointValidatorTest.kt`: اختبارات عنوان HTTPS والرفض الآمن.
- `.github/workflows/android-companion.yml`: بناء APK واختبارات unit على GitHub Actions ورفع Artifact عند النجاح.

**ما يعمل في الكود المضاف:** اقتران VEIO، حفظ التوكن المشفر، عرض الصلاحيات، الشات والسجل، وعناصر تحكم سريعة (قفل الشاشة/الصوت/الميديا) عند امتلاك المفتاح العام وصلاحية `pc:control` للجهاز.

**حدود هذه الدفعة:** لا يوجد APK مثبت أو متحقق بعد؛ لا نعلن نجاح Gradle/Emulator قبل نجاح Actions. لا توجد بعد صور/ملفات/صوت/QR camera/Push notifications/مزامنة خلفية/Replay protection أو certificate pinning. الهاتف يثق في System CAs فقط ويرفض HTTP غير المشفر والشهادات غير الموثوقة.

**أمان الربط:** لا يُمنح `pc:control` عند pairing. يجب منح الصلاحية من VEIO desktop لكل جهاز بشكل منفصل، ويجب أن يكون المفتاح العام للتحكم مفعلاً أيضاً.
