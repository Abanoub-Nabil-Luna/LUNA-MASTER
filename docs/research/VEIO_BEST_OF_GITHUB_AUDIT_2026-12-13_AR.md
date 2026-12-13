# تدقيق أفضل المشاريع المفتوحة المصدر لتطوير VEIO / LUNA

**تاريخ الفحص:** 13 ديسمبر 2026  
**المستودع المستهدف:** `Abanoub-Nabil-Luna/LUNA-MASTER`  
**الفرع الأساس الذي تمت مراجعته:** `main`  
**لقطة VEIO:** `a1323f5f5b783148836c62e1d21e743ea8dfa125`  
**الفرع الذي يحفظ هذا البحث:** `research/veio-best-of-github-2026-12-13`  
**النطاق:** Windows + Android + iOS + خدمات وبرامج رقمية فقط. لا روبوتات مادية ولا سيارات ولا أجهزة خارجية متخصصة.

> هذه الوثيقة نتيجة مراجعة مصادر فعلية وملفات ومستودعات، وليست قائمة أسماء. يجب التمييز بين: كود upstream موجود، وكود مرجعي محفوظ في VEIO، وكود LUNA-native متصل بالتطبيق، وميزة تم اختبارها على جهاز حقيقي. لا تعني النجوم أو وجود الملف أن الميزة جاهزة.

---

## 1. القرار التنفيذي

لا أوصي باستبدال VEIO بإطار واحد، ولا بنقل مشروع كامل وتشغيله بصلاحياته الأصلية. أقوى خيار هو بناء طبقات متخصصة خلف واجهات VEIO الحالية، مع الاحتفاظ ببوابة الصلاحيات والذاكرة ومحرك المهام وسجل التدقيق الذي يملكه المشروع.

| المجال | أقوى مرجع تم العثور عليه | قرار VEIO |
|---|---|---|
| التحكم في Windows | Microsoft UFO² | أخذ التصميم الهجين وبناء Windows Action Adapter أصلي يمر عبر بوابة VEIO |
| متصفح الويب | Browser Use + Playwright | الاحتفاظ بمحول VEIO الحالي؛ تحسين انتقائي فقط |
| عميل Android | LobsterAI Android | استيراد/تكييف طبقة العميل الأصلية على فرع مستقل بعد إزالة خدمات الحساب والهوية الخاصة بالمصدر |
| عميل iOS | LobsterAI iOS | نفس القرار؛ بناء عميل VEIO أصلي فوق بروتوكول VEIO، لا ربطه بخادم Lobster |
| اقتران الأجهزة والبوابة | OpenClaw Gateway | أخذ مبادئ pairing والأدوار والنطاقات وTLS والفصل بين node/operator، لا نسخ Gateway كامل |
| البروتوكول وتجربة التحكم عن بعد | LobsterAI Remote Protocol + OpenClaw Pairing | تصميم بروتوكول VEIO versioned وcapability-gated مع WS/WSS |
| الصوت اللحظي | LiveKit Agents | اعتماده كمرجع ومحرك sidecar اختياري بعد اختبار المقاطعة وزمن الاستجابة؛ لا تشغيل Pipecat وLiveKit معًا افتراضيًا |
| كلمة التنشيط | openWakeWord + Vosk | موجودان بالفعل كمسار اختياري؛ المطلوب تدريب/اختبار كلمة LUNA وإثبات تشغيل الميكروفون |
| تعرف الكلام المصري | QwenCleo-ASR | إبقاؤه خيارًا اختياريًا؛ لا جعله افتراضيًا قبل اختبار E7450 |
| الذاكرة طويلة الأمد | Mem0 | الاحتفاظ بمحول LUNA واختبار الاسترجاع؛ عدم استبدال الذاكرة الحالية بالكامل |
| الذاكرة الزمنية/المعرفية | Graphiti | مرجع اختياري للمرحلة المتقدمة؛ ليس افتراضيًا على جهاز 8GB |
| البحث العميق | GPT Researcher | أخذ نمط التخطيط والبحث والتجميع والتوثيق فقط؛ إبقاء محرك الأدوات والمصادر والموافقات في VEIO |
| الملفات والمستندات | MarkItDown + Docling | MarkItDown موجود؛ Docling إضافة اختيارية للملفات المعقدة فقط |
| تحليل الجداول | DuckDB | مدمج بالفعل اختياريًا؛ لا إعادة استيراد |
| الوكلاء | Orchestrator VEIO الحالي + أنماط LangGraph/CrewAI/Agno | الاحتفاظ بالمحرك الحالي؛ لا إضافة Runtime موازي |
| الأفاتار | TalkingHead + MotionEngine + وحدات VEIO الحالية | الاحتفاظ به؛ المقارنة لا تبرر محركًا ثانيًا ثقيلًا |
| الأمن | بوابة VEIO + مبادئ OpenClaw وLobsterAI وQwen CUA | تقوية الحدود الحالية؛ لا السماح لوكيل upstream بتجاوز بوابة VEIO |

**أولوية عاجلة مكتشفة:** خادم ربط الموبايل الحالي `loky_link` يستخدم HTTP دون TLS. يجب إغلاق هذه الفجوة قبل تعريض التحكم عن بعد خارج شبكة محلية موثوقة، وقبل بناء تطبيق هاتف يمنح جلسات أو ملفات أو تحكمًا.

---

## 2. منهجية البحث

1. فحص شجرة `LUNA-MASTER/main`، ومسارات `modules/` و`tests/` و`docs/research/` و`third_party/` وملفات تقارير الحالة.
2. قراءة ملفات تنفيذ مختارة واختبارات فعلية، وليس الاعتماد على README وحده.
3. فحص بيانات GitHub للمستودعات المرشحة: آخر تحديث/دفع، الترخيص المعلن، اللغة، حجم المشروع، وحالة الأرشفة.
4. مراجعة وثائق المشاريع الرسمية التي توضح البروتوكولات والقيود، وبالأخص Windows UIA، وربط الهاتف، والمقاطعة الصوتية.
5. فصل الاقتباس المعماري عن نقل الشيفرة وعن تشغيل المشروع الأصلي.
6. مراعاة أن جهاز التطوير المستهدف Dell Latitude E7450 بذاكرة 8GB ورسوميات مدمجة؛ لذلك لا يُعتمد أي نموذج رؤية أو صوت كبير محليًا افتراضيًا دون اختبار قياس.
7. احترام سياسة المصدر الحالية في VEIO: الأولوية لتراخيص MIT وApache-2.0 وBSD؛ أما التراخيص الأخرى فتظل مرجعًا فقط حتى مراجعة قانونية صريحة.

### قاعدة قبول المصدر

لا يُقبل أي نقل إلى Runtime لمجرد أن المشروع مشهور أو يملك نجومًا كثيرة. يلزم لكل مكوّن: تحديد الملفات اللازمة، ترخيص كل جزء/نموذج/أصل، توافق Python/Node/Windows/Android/iOS، الاعتماديات والأداء، موضع ربطه في VEIO، اختبارات إساءة الاستخدام، واختبار على الجهاز المستهدف. يجب حفظ `LICENSE` و`NOTICE` وبيانات upstream ونسخة المصدر المثبتة.

---

## 3. ما هو موجود بالفعل داخل VEIO ويجب عدم تكراره

### 3.1 قاعدة المصادر الخارجية

يوضح `docs/research/README.md` أن الملفات موزعة إلى أربع طبقات مختلفة:

- `docs/research/`: تقارير وقرارات ومقارنات فقط.
- `docs/research/imported/`: مقتطفات ومراجع upstream، وليست Runtime.
- `third_party/`: نسخ خارجية أوسع محفوظة للمراجعة، وليست Runtime تلقائيًا.
- `modules/`: تنفيذ VEIO الفعلي الذي قد يتصل بالتطبيق بحسب مسار الاستدعاء والاختبار.

التقرير نفسه يسجل وجود مصادر محفوظة مثل Browser Use وOpenEidon وLobsterAI وQwenCleo-ASR وVoiceTuT وMarkItDown وMCP SDK وInspect AI وA2A SDK، ويشرح حدود كل نسخة. لذلك **لا يجوز اعتبار الملف المحفوظ ميزة مفعّلة**.

### 3.2 القدرات التي لا تبدأ من الصفر

| القدرة | ما وجدته في VEIO | العمل الحقيقي المتبقي |
|---|---|---|
| وكيل المتصفح | `loky_browser_agent.py` ومحول Playwright ولقطات DOM/ARIA | اختبار مواقع حقيقية أكثر، وتوسيع حالات الصفحات التفاعلية مع بقاء حماية URL |
| Windows UIA | `loky_windows_uia.py` للقراءة البنيوية | إضافة التنفيذ التفاعلي والتحقق بعد الإجراء عبر بوابة VEIO |
| التحكم المرئي | ComputerAgent والتقاط الشاشة ومسار إجراء محدود | توحيد UIA + Native API + GUI fallback واختبار Windows |
| التحكم من الهاتف | `loky_link.py` و`loky_pc_remote.py` | TLS/WSS، بروتوكول إصدارات، تطبيقان أصليان، اختبار اقتران ونقل طرف لطرف |
| الصوت | Faster-Whisper وEdge TTS وخيارات QwenCleo وVoiceTuT | قياس فعلي على E7450، واختبار ميكروفون ومقاطعة وصوت مصري |
| Wake Word | `luna_background_voice.py` وopenWakeWord/Vosk اختياريًا | تجهيز نموذج LUNA واختبار حساسية/إيجابيات كاذبة/استهلاك بطارية |
| الذاكرة | ذاكرة متعددة الأنواع، SQLite/JSON، BM25/trigrams وembeddings اختيارية | Benchmark استرجاع عربي زمني وتقييم التناقضات والحذف |
| الوكلاء والمهام | Orchestrator وToolAgent وTaskOrchestrator وDurableRunner وBackgroundHost | ضمان أن كل العمليات المهمة موصولة في UI وأن الاستئناف لا يكرر أثرًا جانبيًا |
| Skills وMCP وA2A | وحدات ومهايئات قائمة | ربط حسابات حقيقية مع OAuth وموافقة المستخدم واختبارات حيّة |
| Office | قارئ ملفات وتصدير ومهارات DOCX/XLSX/PPTX وفاحص OOXML | محرر تفاعلي حي إن قرر المنتج ذلك؛ لا نسخ واجهة Electron كاملة |
| تحليل البيانات | DuckDB 2.0.1 اختياري ومحدود الصلاحيات | قياس الذاكرة والزمن على ملفات فعلية في Windows |
| الأفاتار | TalkingHead وMotionEngine وواجهات سلوك وحركة | اختبار بصري على Windows وتقييم سلاسة الجهاز |
| الأمن | Luna Gate، fail-closed، موافقات، قيود مسارات وسجل تدقيق | اختبار نقل الموبايل وWindows فعليًا ومراجعة كل Adapter جديد |

### 3.3 أخطاء التفسير التي يجب تجنبها

- وجود `third_party/lobsterai/` لا يعني وجود تطبيق Android أو iOS في مستودع VEIO؛ راجعت المسارات، ونسخة LobsterAI الحالية في VEIO لا تتضمن `apps/android` أو `apps/ios`.
- وجود محول Mem0 لا يعني أن Mem0 هو مخزن الذاكرة الافتراضي أو أنه اجتاز اختبارًا على Windows.
- وجود LiveKit/Pipecat sidecar لا يعني أن الصوت اللحظي جاهز؛ يحتاج مفاتيح/خدمات واختبارًا حقيقيًا.
- وجود `luna_background_voice.py` لا يعني أن Wake Word يعمل الآن على ميكروفون الجهاز.
- وجود اختبارات offline لا يعادل اختبار Windows أو Android أو iOS.
- وجود 160 ميزة لها تمرين وظيفي ومسار فشل لا يعطي حالة verified_complete دون إثبات جهاز حقيقي.

---

## 4. أفضل تنفيذ للتحكم في Windows

### المرشح الأول: Microsoft UFO²

المستودع: https://github.com/microsoft/UFO  
الترخيص المعلن: MIT  
اللغة: Python  
لقطة الرأس التي تمت مراجعتها: `eae3c0a8d168c47cb10df0652e293e092eda1078`  
آخر دفع ظهر في الفحص: 14 أكتوبر 2026.

لماذا هو الأقوى معماريًا لهذه الوظيفة:

1. يقسم المهمة بين HostAgent ينسق التطبيقات وAppAgent يتعامل مع التطبيق المختار.
2. يجمع Windows UI Automation مع Win32 وWinCOM وواجهات تطبيقات أصلية عند توفرها.
3. يستخدم GUI والرؤية كمسار احتياطي عند غياب واجهة برمجية موثوقة.
4. يفصل سياق التطبيق وبياناته وحالة تنفيذه عن المخطط العام.
5. يوفر وثائق لتسجيل التطبيقات والوكلاء وتقييم المهمات.

**قرار VEIO:** لا تنقل UFO كاملًا إلى Runtime. انسخ/أعد تطبيق العقود وأنماط الاختبارات فقط داخل محول أصلي.

### التصميم المطلوب داخل VEIO

`WindowsActionAdapter` يجب أن يعمل بهذا الترتيب:

1. يحدد التطبيق والنافذة النشطة وهوية العملية.
2. يقرأ شجرة UIA البنيوية مع حجب قيم حقول النص الحساسة افتراضيًا.
3. يبحث عن Native API مدعومة للتطبيق (Excel/Word/المتصفح/نظام الملفات) قبل استخدام النقر المرئي.
4. يستخدم UIA patterns مثل Invoke/Value/Selection/ExpandCollapse/Scroll عندما يكون ذلك متاحًا.
5. يستخدم الماوس والكيبورد كـfallback فقط، لا كآلية أولى لكل شيء.
6. يطلب موافقة VEIO المركزية قبل الكتابة/الإرسال/الحذف/تغيير الإعدادات أو تنفيذ فعل عالي الأثر.
7. ينفذ إجراءً واحدًا أو مجموعة صغيرة محددة.
8. يعيد قراءة الحالة ويتحقق من النتيجة من مصدر مستقل.
9. يحفظ سجلًا لا يحتوي على أسرار أو نصوص خاصة غير لازمة.
10. يسمح بالإيقاف الفوري ويمنع الاستمرار بعد إلغاء الصلاحية.

### ملفات upstream التي تستحق الدراسة

- UFO² overview: https://github.com/microsoft/UFO/blob/main/documents/docs/ufo2/overview.md
- Host Agent: https://github.com/microsoft/UFO/tree/main/documents/docs/ufo2/host_agent
- App Agent: https://github.com/microsoft/UFO/tree/main/documents/docs/ufo2/app_agent
- mobile/device agent architecture: https://github.com/microsoft/UFO/tree/main/documents/docs/tutorials/creating_device_agent

### المرشح الثاني: Qwen Open Computer Use

المستودع: https://github.com/QwenLM/open-computer-use  
الترخيص الرئيسي: Apache-2.0 مع إشعارات تراخيص مكونات منفصلة.  
لقطة الرأس: `4b5940becd4810f13fc9d8f775e3770fc64775f4`  
الحالة التي ظهرت في README: 0.28 development snapshot، مع تحضير إصدار 0.32.0؛ ليست حزمة إنتاج مستقرة مثبتة.

نقاط القوة:
- Runtime أصلي بلغة Rust للتحكم في سطح المكتب.
- Windows UIA وWin32 input/capture.
- Python وTypeScript SDK وMCP.
- API موحدة للماوس والكيبورد والشاشة والتطبيقات.
- توثيق للمشكلات الصعبة في UIA وCOM والـDPI واستعادة العناصر القديمة.

القيود:
- يحتاج Node.js 22+ وRustup وVisual Studio C++ Build Tools وWindows SDK لبناء المصدر.
- بعض أجزاء المشروع ذات تراخيص مختلفة؛ يجب تدقيق كل مجلد/ملف قبل النقل.
- وصف المستودع يعلن أنه development snapshot لا يساوي إصدارًا مستقرًا.
- التحكم في سطح المكتب يصل إلى التطبيقات والملفات المتاحة لحساب Windows نفسه، لذلك لا يجوز تشغيله كقناة منفصلة تتجاوز Luna Gate.

**القرار:** مرجع تقني ممتاز للاختبار المقارن، لكن لا نعتمده كـdriver افتراضي قبل وجود إصدار release موقّع، وحزمة قابلة لإعادة البناء، ومراجعة أمنية، واختبار أداء على جهاز المالك. لا تضع عملية Rust/Node ضخمة في النسخة الأساسية الحالية.

### لماذا لا ننسخ Microsoft OmniParser الآن؟

OmniParser قوي في GUI grounding وتحويل المشهد إلى عناصر وإحداثيات، لكنه ليس أفضل خيار افتراضي لهذا الجهاز:
- ترخيص مستودع الشيفرة ليس MIT/Apache بسيطًا (CC-BY-4.0 في سجل المراجعة الحالي).
- خط الرؤية يعتمد على نماذج كشف/وصف وصور وموارد GPU/ذاكرة أكبر.
- سجل VEIO يذكر أن فهم الشاشة العميق متوقف بقرار سابق.
- بعض ملفات الأوزان/الإصدارات لها تراخيص مختلفة؛ لا يجوز الخلط بين ترخيص كود المستودع وترخيص كل وزن.

المصدر: https://github.com/microsoft/OmniParser  
القرار: مرجع تصميم فقط الآن. لا نسخ ولا إضافة اعتماد افتراضي. إعادة النظر فقط في MIT model components محددة وبعد اختبار الأداء والترخيص.

---

## 5. أفضل بنية لتطبيق الهاتف والتحكم عن بعد

### المرشح الأول لطبقة تطبيق الموبايل: LobsterAI

المستودع: https://github.com/netease-youdao/LobsterAI  
الترخيص: MIT، مع تراخيص منفصلة للأصول والمكونات المرفقة.  
لقطة الرأس التي تمت مراجعتها: `129c2f0e83e9bdc46fb06c1f61e492a113a9c9d8`  
اللغة: TypeScript على سطح المكتب، Kotlin على Android، Swift على iOS.

المسارات التي تمت مراجعتها مباشرة:

- Android: `apps/android/README.md`
- iOS: `apps/ios/README.md`
- بروتوكول التحكم عن بعد: `apps/ios/docs/remote-control.md`
- Android real-time: `apps/android/app/src/main/java/com/youdao/lobsterai/RemoteRealtime.kt`
- Android approvals: `apps/android/app/src/main/java/com/youdao/lobsterai/RemoteApprovals.kt`
- Android device model: `apps/android/app/src/main/java/com/youdao/lobsterai/RemoteDevices.kt`
- Android background sync: `apps/android/app/src/main/java/com/youdao/lobsterai/RemoteBackgroundSyncService.kt`
- iOS API client: `apps/ios/LobsterAI/Remote/RemoteAPIClient.swift`
- iOS bootstrap: `apps/ios/LobsterAI/Remote/RemoteBootstrapCoordinator.swift`

لماذا هو أقوى من مجرد واجهة موبايل:
- Android مبني بـKotlin وJetpack Compose.
- iOS مبني بـSwift/SwiftUI.
- متابعة الجلسات والمهام والنتائج من الهاتف.
- مزامنة تقدم الوكيل بصورة آنية عبر WebSocket، مع بقاء HTTP snapshot هو مصدر الحقيقة.
- دعم الأسئلة التوضيحية وطلبات الموافقة.
- عرض الملفات الناتجة وتنزيلها مع ETag وRange وSHA-256.
- فصل الصلاحيات والقدرات حسب الجهاز والجلسة.
- التعامل مع انقطاع الشبكة والاسترجاع وعدم اعتبار الاتصال الآني دليلًا وحيدًا على الحالة.
- خلفية Android تلتزم بحد زمني ولا تدعي تشغيلًا غير محدود بعد قتل التطبيق.

**قرار VEIO:** هذا أفضل مصدر لهيكل التطبيقين وتجربة العميل والبروتوكول. لكن لا تنقل تطبيقه كما هو:
1. لا تنقل حساب Youdao أو تسجيل الدخول أو Billing أو خدماتهم الخاصة.
2. لا تنقل شعار LobsterAI أو الهوية أو الأصول المرئية.
3. لا تربطه بخادمهم أو API الخاص بهم.
4. افصل عميل الموبايل عن Backend عبر واجهة `VEIORemoteClient`.
5. استبدل حساباتهم بهوية اقتران VEIO وتخزين credentials محمي.
6. اكتب عقدًا خاصًا بـVEIO لجلسة المستخدم والأجهزة والمهام والموافقات والملفات.
7. دقق كل الأصول والخطوط والحزم والترخيص قبل إعادة التوزيع.

### المرشح الثاني لبنية Gateway والأمان: OpenClaw

المستودع: https://github.com/openclaw/openclaw  
الترخيص: MIT  
لقطة الرأس: `81816403934eb7e4fe04f4a0480e3dde157cc2e0`  
المشروع نشط جدًا وكبير جدًا؛ لا أوصي بتحميل Runtime كامل على E7450.

أفضل ما نأخذه:
- Gateway واحدة هي مصدر الحقيقة للجلسات والأجهزة والقنوات.
- WebSocket كبروتوكول نقل typed.
- كل عميل يعلن role وscope عند المصافحة.
- فصل operator عن node.
- اقتران جهاز بموافقة بشرية، لا بمجرد وجوده على الشبكة المحلية.
- فصل اعتماد الاقتران المؤقت عن هوية الجهاز طويلة الأجل.
- الموافقة على قدرات الجهاز نفسها، وليس الجهاز فقط.
- صلاحية كل عقدة محصورة في capability/command surface الموافق عليه.
- TLS حقيقي للاتصال من خارج الجهاز؛ مع certificate pinning أو Tailscale Serve عند الحاجة.
- إبطال هوية الجهاز وإعادة الاقتران عند تغيير النطاقات.

مصادر رسمية:
- Pairing: https://docs.openclaw.ai/channels/pairing
- Node pairing: https://docs.openclaw.ai/gateway/pairing
- Gateway protocol: https://docs.openclaw.ai/gateway/protocol
- Android connection: https://docs.openclaw.ai/android
- Architecture: https://docs.openclaw.ai/architecture

**قرار VEIO:** استخدم مفاهيم gateway وpairing وroles وscopes كمرجع، مع إبقاء تنفيذ VEIO خفيفًا ومملوكًا للمشروع. لا تنقل كل OpenClaw؛ حجمه واعتمادياته ودوره أوسع من احتياج عميل VEIO.

### الفجوة الأمنية الحالية في VEIO

من مراجعة `modules/core/integrations/loky_link.py`:
- خادم `ThreadingHTTPServer` يستمع افتراضيًا على `0.0.0.0:8765`.
- الاتصال HTTP صريح دون TLS، والتوثيق يحمل Bearer token.
- كود الاقتران صالح 120 ثانية ولمرة واحدة، مع قفل بعد خمس محاولات خاطئة.
- التخزين يحتفظ ببصمة SHA-256 للتوكن، ويمكن فصل الأجهزة.
- التحكم بالكمبيوتر مقفول افتراضيًا.
- الأفعال المسموحة محددة؛ لا يوجد تنفيذ shell عام.
- `PcRemote` يفرض Luna Gate عند نقطة التنفيذ للأفعال المحمية، والتوكن المحلي لا يتجاوز الموافقة المركزية.
- المسارات تحجب مجلدات وملفات حساسة مثل `.ssh` و`.env` وبيانات الاعتماد.

**التقييم:** منطق الصلاحيات والأفعال جيد كبداية، لكن النقل نفسه غير مناسب للتوسع خارج شبكة موثوقة لأنه غير مشفر. السماح بعناوين Private/Tailscale لا يحول HTTP إلى TLS. يجب ألا نعتبر اقترانًا ناجحًا دليلًا على قناة آمنة.

### خطة إصلاح الربط قبل توسعة الموبايل

P0:
1. لا تسمح باتصال غير مشفر من شبكة عامة أو Tailscale؛ استخدم HTTPS/WSS بشهادة صحيحة أو Tailscale Serve.
2. اجعل HTTP غير المشفر محصورًا في loopback/dev emulator فقط، أو عطّله عند تفعيل أي تحكم عن بعد حقيقي.
3. ضف هوية جهاز بمفتاح عام/خاص أو credential محمي بدل Bearer token ثابت فقط.
4. افصل bootstrap token قصير العمر عن device credential المستمر.
5. اجعل موافقة الجهاز والقدرات خطوتين منفصلتين؛ الاقتران لا يعني تفعيل التحكم.
6. اعمل scopes مستقلة: chat، memory.read، memory.write، files.read، screen.read، pc.control، approvals.respond.
7. أي توسيع للصلاحيات يحتاج موافقة جديدة؛ أي revocation يوقف الجلسات القائمة.
8. استخدم nonce/sequence/timestamps لمنع replay وتكرار الأوامر.
9. لا ترسل نصوص الرسائل أو الملفات في السجلات؛ سجل metadata منقحًا.
10. اختبر انقطاع الشبكة، سرقة token، إعادة استخدام طلب قديم، تبديل الجهاز، انتهاء الاقتران، وسحب الموافقة أثناء تنفيذ أمر.

---

## 6. الصوت والصوت اللحظي

### LiveKit Agents — الخيار الأقوى لزمن المحادثة الحقيقي

المستودع: https://github.com/livekit/agents  
الترخيص: Apache-2.0  
لقطة الرأس: `aabdd059beb9e3701d75c14737782e5827e192c2`  
موجود بالفعل في VEIO كمرجع/sidecar اختياري.

القوة:
- إدارة دورة حياة جلسة الصوت.
- turn detection وendpointing.
- مقاطعة المساعد أثناء الكلام.
- adaptive interruption لتجنب اعتبار كل صوت قصير مقاطعة.
- preemptive generation لتقليل latency عند الحالات المناسبة.
- full-duplex/realtime model paths.
- مراقبة وتجميع أخطاء وتوقيت الجلسة.

مصادر:
- https://docs.livekit.io/agents/logic/turns/
- https://docs.livekit.io/agents/logic/turns/tuning/
- https://docs.livekit.io/agents/reference/turn-handling-options/

**القرار:** LiveKit هو المرشح الأول لمسار Real-Time Voice إذا اجتاز اختبار الجهاز، لكنه لا يستبدل ميكروفون Windows/مسار offline الأساسي. لا تشغل Pipecat وLiveKit كمسارين متوازيين افتراضيًا؛ اختَر واحدًا لكل نمط استخدام.

### الصوت المحلي وكلمة الاستيقاظ

موجود:
- Faster-Whisper.
- Vosk.
- openWakeWord.
- مسار LUNA background voice.
- VoiceTuT-TTS اختياري.
- QwenCleo-ASR اختياري.

القرارات:
- احتفظ بـFaster-Whisper كمسار ASR معروف.
- احتفظ بـVosk كخيار خفيف/Offline.
- احتفظ بـopenWakeWord لكن لا تعلن أن كلمة «لونا» دقيقة قبل وجود نموذج أو اختبار حقيقي.
- QwenCleo-ASR مرشح قوي للعربية المصرية في اختبار صاحبه المنشور، لكنه 1.7B ويتطلب أوزانًا واعتماديات؛ اجعله اختياريًا أو خدمة نموذجية لا افتراضيًا على E7450.
- VoiceTuT قد يكون مناسبًا لتوليد المصرية، لكن checkpoint المنشور كبير نسبيًا؛ لا تحمله تلقائيًا ولا تجعله شرط تشغيل.
- أي benchmark يجب أن يستخدم نفس ملفات التسجيلات المصرية، ومستويات الضوضاء، ومزيج العربي/الإنجليزي، ويقيس WER/CER والـlatency وRAM.

### مرشح خفيف إضافي: Audar-ASR Flash

يوجد نموذج أصغر معلنًا باسم Audar-ASR Flash (0.78B) ويدعم العربية المصرية حسب بطاقة النموذج. أرقام الجودة المنشورة تختلف باختلاف مجموعة الاختبار ومصدر القياس، ولا يجوز مقارنتها مباشرة بأرقام QwenCleo من مجموعة مصرية مختلفة.

**قرار الترخيص:** لا تضف الكود/الأوزان إلى VEIO الآن؛ الترخيص المعلن خاص بالمشروع وليس MIT/Apache/BSD وفق سجل التبني في VEIO. يمكن الاحتفاظ به Benchmark خارجي فقط بعد مراجعة قانونية صريحة.

---

## 7. الذاكرة والاستمرارية

### Mem0

المستودع: https://github.com/mem0ai/mem0  
Apache-2.0، لقطة الرأس: `50d6f4435b39a94fcc410fc25b45e237849d3bc5`.

قوته:
- طبقة ذاكرة منفصلة عن النموذج.
- user/session/agent scoped memory.
- استخراج حقائق من المحادثة وإضافتها وتحديثها.
- بحث دلالي مع تقنيات استرجاع إضافية في بعض المسارات.

VEIO لديه محول Mem0 وembeddings وذاكرة خاصة، لذلك القرار هو اختبار المقارنة وليس الاستبدال. يجب مقارنة:
- استرجاع اسم/تفضيل عربي بعد عدة جلسات.
- استبدال معلومة قديمة بمعلومة أحدث.
- التمييز بين ذاكرة المستخدم وذاكرة مشروع.
- عدم حفظ كلمة مرور أو token.
- الحذف الكامل من الفهرس والنسخ.
- Recall@k وMRR ووقت الاسترجاع وRAM.

### Graphiti

المستودع: https://github.com/getzep/graphiti  
Apache-2.0، لقطة الرأس: `d34b01a4c3931ee320ced9ac72756075f970d3d1`.

قوته:
- معرفة مترابطة وذات زمن.
- الاحتفاظ بتاريخ تغيّر الحقائق ومصدرها.
- دمج البحث الدلالي وBM25 graph traversal.

قيوده:
- يحتاج قاعدة Graph أو backend منفصل وإدارة إضافية.
- يزيد عدد الخدمات والموارد ونقاط الفشل.

**القرار:** لا تشغله افتراضيًا على E7450. يمكن جعله إضافة مستقبلية لمكتبة معرفة كبيرة فقط إذا أثبتت اختبارات الذاكرة الحالية قصورًا لا يمكن علاجه بمحرك SQLite/FTS/embeddings.

### Letta وLangGraph

- Letta: https://github.com/letta-ai/letta — Apache-2.0.
- LangGraph: https://github.com/langchain-ai/langgraph — MIT.

كلاهما مرجع قوي للـstateful agents وcheckpoints. لكن VEIO يملك EventBus وTaskOrchestrator وDurableRunner وSQLite checkpoints. لا تدخل runtime ثالثًا قبل اختبار الاستئناف بعد انهيار العملية وضمان عدم تكرار side-effects.

---

## 8. البحث العميق والويب

### GPT Researcher

المستودع: https://github.com/assafelovic/gpt-researcher  
Apache-2.0، لقطة الرأس: `38bfe6814ef48dd9b8787b5f851a3c18236848ef`.

قوته:
- تقسيم سؤال واسع إلى محاور.
- جمع مصادر متعددة بدل الاعتماد على نتيجة واحدة.
- تجميع المعلومات في تقرير ذي بنية.
- استخدام موفرات بحث/نماذج قابلة للتبديل.
- نمط researcher/writer/reviewer بحسب الإعداد.

القيود:
- المشروع لا يمنح تلقائيًا مصادر بحث أو مفاتيح API مجانية.
- قد يحتاج أكثر من مزود/خدمة؛ التكلفة والحدود تعتمد على الإعداد.
- يحتاج تقييمًا ضد التكرار، وضعف المصادر، والاقتباس غير الدقيق، وحقن التعليمات داخل الصفحات.

**قرار VEIO:** لا تستبدل محرك المتصفح/البحث الحالي. اقتبس workflow فقط:
1. صياغة أسئلة فرعية.
2. تحديد نوع المصدر المطلوب لكل سؤال.
3. جمع المصادر مع الوقت والتاريخ.
4. استخراج الأدلة والاقتباسات.
5. مقارنة المصادر المتعارضة.
6. تحديد ما لم يتم إثباته.
7. كتابة التقرير مع روابط المصدر.
8. مراجعة نهائية تلقائية لكفاية الأدلة.
9. إعادة البحث في الفجوات قبل تسليم التقرير.

مرشح آخر: `langchain-ai/open_deep_research` MIT لكنه مؤرشف في لقطة الفحص، ولذلك لا أفضله على GPT Researcher النشط.

---

## 9. المستندات والصور والبيانات

### MarkItDown

المستودع: https://github.com/microsoft/markitdown  
MIT، موجود بالفعل في تكامل VEIO الاختياري.

القرار: الاحتفاظ به كقارئ تحويل خفيف؛ لا تكرر إضافته.

### Docling

المستودع: https://github.com/docling-project/docling  
MIT، لقطة الرأس: `8020a63ab69d73335a8f2d50ff5a58f24eca3fb4`.

قوته:
- استخراج بنية صفحات ومستندات معقدة.
- الجداول وتخطيط الصفحات.
- مسارات OCR وPDF.
- التحويل إلى تمثيل مناسب للبحث وRAG.

القيود:
- اعتماديات ونماذج إضافية.
- ليس خيارًا افتراضيًا مناسبًا لجهاز E7450 دون اختبار CPU/RAM.
- قد يتطلب تنزيل نماذج؛ لا يجب السماح بتنزيل تلقائي في Runtime.

**القرار:** خيار Optional للملفات المعقدة (PDF ممسوح/جداول معقدة/صفحات متعددة الأعمدة)، بينما MarkItDown يظل المسار الخفيف الافتراضي.

### DuckDB

موجود بالفعل في VEIO بإصدار اختياري مثبت 2.0.1، مع سقوف ذاكرة 512MB وخيطين وحد ملف 256MB وموافقة قراءة ومنع وصول خارجي ورفض SQL حر. لا تعِد استيراده؛ المطلوب اختبار أداء حقيقي على الجهاز.

---

## 10. الوكلاء والمهارات والتكاملات

### ما لا يجب استبداله

- Orchestrator الحالي.
- ToolAgent الحالي.
- بوابة Luna Gate.
- EventBus وعقود الأحداث.
- DurableRunner.
- ApprovalInbox.
- IntegrationHub وMCP/A2A adapters.
- Skills loader.
- Browser agent.

المشروعات المرجعية:
- CrewAI: https://github.com/crewAIInc/crewAI
- Agno: https://github.com/agno-agi/agno
- LangGraph: https://github.com/langchain-ai/langgraph
- OpenHands: https://github.com/OpenHands/OpenHands
- MCP Python SDK: https://github.com/modelcontextprotocol/python-sdk

هذه المشاريع تساعد في تصميم الوكلاء والحالات والمهام والأدوات، لكن تشغيل أطر كاملة بجانب محرك VEIO الحالي يضاعف lifecycle والذاكرة والتبعيات والموافقات. خذ pattern أو اختبارًا أو Adapter واحدًا عند وجود فجوة مثبتة فقط.

### OpenHands

أقوى مشروع متخصص في تطوير البرمجيات والبيئات المعزولة. مناسب كمرجع لأداة برمجية متخصصة أو benchmark؛ لا تجعل كامل Runtime الخاص به هو مدير كل مهام LUNA.

---

## 11. الواجهة والأفاتار

VEIO يملك بالفعل Qt/PySide6 وواجهة Frost وTalkingHead وMotionEngine ووحدات العرض. لا يوجد مبرر لاستبدال كل ذلك بمشروع Electron أو Unity.

ما نقتبسه من LobsterAI:
- عرض خطوات المهمة والنتيجة في Timeline.
- بطاقات موافقة واضحة.
- حالة الجهاز/الجلسة والاتصال.
- استعادة الحالة عند الرجوع للشاشة.
- معاينة النتائج والملفات داخل التطبيق.
- واجهة جوال متجاوبة وشاشات منفصلة للمحادثة/الأجهزة/المهام.

ما نقتبسه من OpenClaw:
- إدارة الأجهزة والأذونات في شاشة واحدة.
- إظهار capability scopes الفعلية.
- حالة اتصال Gateway وسحب الصلاحية.

ما نقتبسه من TARS/Samantha/JARVIS كتصميم تجربة:
- الشخصية لا تتحكم في الصلاحية.
- إعدادات رسمية/اختصار/دعابة/مبادرة منفصلة.
- إشارات بصرية تعبر عن حالة العمل، التفكير، الموافقة، الخطأ، والانتظار.
- لا تستخدم تعبيرًا بصريًا ليعلن أن العملية نجحت؛ النجاح مصدره نتيجة الأداة فقط.

---

## 12. مصفوفة الترخيص والقرار

| المشروع | الترخيص المعلن/المراجعة | القرار |
|---|---|---|
| Microsoft UFO | MIT | أخذ أنماط Windows والتحقق |
| LobsterAI | MIT مع إشعارات أصول منفصلة | مرشح لنقل هيكل Android/iOS بعد إزالة الخدمات الخاصة بالمصدر |
| OpenClaw | MIT | Gateway/pairing/scopes patterns فقط |
| Qwen Open Computer Use | Apache-2.0 رئيسي ومكونات منفصلة | مرجع/Benchmark حتى إصدار مستقر ومراجعة كل مكون |
| LiveKit Agents | Apache-2.0 | sidecar اختياري للصوت اللحظي |
| Mem0 | Apache-2.0 | benchmark ومحول اختياري |
| Graphiti | Apache-2.0 | مرجع مستقبل للذاكرة الزمنية؛ ليس Runtime افتراضيًا |
| GPT Researcher | Apache-2.0 | اقتباس workflow وملفات محددة بعد فحص الاعتماديات |
| Docling | MIT | Optional ثقيل للملفات المعقدة |
| MarkItDown | MIT | موجود بالفعل |
| DuckDB | MIT | موجود بالفعل |
| Browser Use | MIT | مكيّف بالفعل |
| CrewAI | MIT | patterns موجودة بالفعل |
| LangGraph | MIT | patterns موجودة بالفعل |
| OmniParser GitHub | CC-BY-4.0 بحسب سجل فحص VEIO؛ أوزان فرعية بتراخيص مختلفة | لا نسخ للكود الآن |
| Audar-ASR | رخصة AudarAI خاصة وليست MIT/Apache/BSD | Benchmark قراءة فقط حتى مراجعة الترخيص |

يجب دائمًا فحص ملفات LICENSE داخل المجلد/الحزمة/الوزن نفسه؛ عمود الترخيص في GitHub وحده لا يكفي إذا كان المستودع يضم أصولًا أو نماذج فرعية مختلفة.

---

## 13. ترتيب التنفيذ المقترح

### P0 — إغلاق الأساس قبل أي توسعة جديدة

1. حل فشل GitHub Actions الحالي والتحقق من سبب الفشل الفعلي.
2. اختبار آخر commit على Windows.
3. تقوية `loky_link`: WSS/TLS، device identity، scopes، replay protection، revoke.
4. عدم فتح التحكم البعيد خارج بيئة موثوقة قبل إغلاق النقل غير المشفر.
5. اختبار اقتران هاتف حقيقي مع Windows من أول QR حتى سحب الصلاحية.

### P1 — Windows Control Adapter

1. بناء واجهة موحدة لاختيار Native API/UIA/GUI.
2. استلهام UFO² وQwen CUA.
3. إبقاء جميع الأفعال خلف Luna Gate.
4. اختبار Explorer وChrome/Edge وNotepad وWord وExcel.
5. لكل عملية: pre-state → action → post-state verification.
6. منع إرسال/حذف/شراء/تغيير حساس دون موافقة صريحة.

### P2 — Android Companion

1. استيراد/تكييف `apps/android` من LobsterAI على فرع منفصل بعد فحص كل الملفات.
2. استبدال هوية Youdao/Billing/Telemetry بخدمات VEIO.
3. بناء `VEIORemoteClient` بواجهات transport واضحة.
4. ربط الأجهزة والجلسات والمهام والموافقات والملفات.
5. دعم reconnect/backoff/sequence replay/authoritative HTTP snapshots.
6. احترام أذونات Android وقيود foreground service؛ لا ادعاء استماع دائم بلا إذن ونوع خدمة صحيح.

### P3 — iOS Companion

1. تكييف `apps/ios` من LobsterAI بعد تدقيق التراخيص والأصول.
2. إزالة auth والبنية الحسابية الخاصة بالمصدر.
3. ربط App Intents/Shortcuts حيث تسمح تطبيقات iOS.
4. لا تدّعِ التحكم في واجهة أي تطبيق iPhone بشكل عام؛ استخدم التكاملات الرسمية والأفعال التي يعلنها التطبيق.
5. اختبار lifecycle وإيقاف التطبيق بالخلفية واستعادة المزامنة.

### P4 — صوت LUNA

1. تشغيل openWakeWord + Vosk على الميكروفون الحقيقي.
2. قياس الاستهلاك طوال جلسة idle.
3. مقارنة QwenCleo وFaster-Whisper على عينة مصرية ثابتة.
4. مقارنة VoiceTuT/Edge TTS بعينات استماع عمياء.
5. اختبار المقاطعة مع LiveKit وقياس false interruption وlatency.
6. اعتماد engine واحد افتراضيًا وترك البقية اختيارات اختيارية.

### P5 — البحث والملفات والذاكرة

1. إدخال GPT Researcher workflow داخل orchestration الحالي، لا كخادم مستقل.
2. ربط كل claim بمصدر وتاريخ ورقم صفحة/فقرة إن أمكن.
3. إضافة Docling Optional للملفات المعقدة.
4. اختبار الاسترجاع العربي والذاكرة الزمنية قبل اختيار Graph DB.
5. إبقاء DuckDB وMarkItDown الحاليين، لا تكرار أدواتهما.

### P6 — تجربة الاستخدام

1. واجهة أجهزة ومهام وموافقات متوافقة على Windows والموبايل.
2. إظهار حالة الوكيل والخطوات والنتائج والأخطاء.
3. مزامنة الجلسة عبر الأجهزة.
4. تخصيص الأفاتار والصوت والشخصية دون ربط الهوية بالصلاحيات.
5. اختبار UX بصري وأداء على شاشة الجهاز الحقيقي.

---

## 14. معايير القبول قبل إعلان أي ميزة «مكتملة»

| المجال | دليل الإغلاق المطلوب |
|---|---|
| Windows automation | اختبار على Windows حقيقي، مع قراءة ما قبل/بعد، وموافقة، وسجل تدقيق، واختبار رفض |
| Mobile pairing | Android/iOS حقيقيان؛ اقتران/إلغاء/إعادة اقتران/انقطاع/توسعة صلاحية |
| WSS/TLS | شهادة صحيحة، وفشل مغلق عند خطأ TLS، وسحب credentials |
| Android lifecycle | اختبار التطبيق في foreground/background/process death، دون ادعاء استمرار غير مدعوم |
| iOS lifecycle | اختبار قيود الخلفية وShortcuts/App Intents |
| Voice | تسجيلات عربية مصرية فعلية، WER/CER، latency، CPU/RAM، false wake |
| Memory | مجموعة أسئلة مصرية، current-vs-old facts، privacy deletion، Recall@k |
| Deep research | دقة المصادر، حداثة الحدث مقابل تاريخ النشر، تغطية المحاور، عدم اختلاق citations |
| Documents | PDF/DOCX/PPTX/XLSX فعلية، عربية، جداول، صور، ملفات تالفة/ضارة |
| Agents | إيقاف/استئناف عند كل خطوة، منع تكرار الأثر الجانبي، موافقات منتهية |
| UI/Avatar | تشغيل بصري على Windows E7450 وقياس الإطارات والذاكرة |

---

## 15. التوصية النهائية

**ما يجب أخذه أولًا:**

1. من LobsterAI: تطبيقَا Android وiOS، وعميل الموبايل، وTimeline والموافقات وتنزيل النتائج الآمن. هذا أكبر مكوّن جديد غير موجود كعميل أصلي في مستودع VEIO.
2. من OpenClaw: نموذج Gateway/pairing/roles/scopes/TLS، وليس المشروع كاملًا.
3. من Microsoft UFO²: طبقة Windows hybrid action design واختبارات التطبيقات.
4. من LiveKit: إدارة المقاطعة والـturn detection في الصوت اللحظي.
5. من GPT Researcher: خطة البحث متعدد المراحل وتجميع التقرير والمراجعة، لا Runtime مستقل.
6. من Docling: parser اختياري للمستندات الصعبة.
7. من Qwen CUA: benchmark لعمليات Windows UIA وإمكانية driver مستقبلي بعد استقرار الإصدار.

**ما يجب الاحتفاظ به كما هو وعدم استبداله حاليًا:** Luna Gate، الذاكرة الحالية، محرك الوكلاء، EventBus، DurableRunner، Browser Agent، MarkItDown، DuckDB، Skills/MCP، وTalkingHead/MotionEngine.

**ما يجب عدم إضافته افتراضيًا:** OmniParser الكامل، Graphiti مع قاعدة بيانات Graph، Qwen CUA development snapshot، نماذج ASR/TTS كبيرة، أو Runtime كامل ثانٍ للوكلاء. هذه خيارات مستقبلية أو مراجع وليست تحسينات آمنة بمجرد تنزيلها.

---

## 16. روابط المصدر الرسمية التي تمت مراجعتها

### Windows وComputer Use
- https://github.com/microsoft/UFO
- https://github.com/QwenLM/open-computer-use
- https://github.com/microsoft/OmniParser

### تطبيقات الهاتف والبوابة
- https://github.com/netease-youdao/LobsterAI
- https://github.com/openclaw/openclaw
- https://docs.openclaw.ai/gateway/protocol
- https://docs.openclaw.ai/gateway/pairing
- https://docs.openclaw.ai/android

### الصوت
- https://github.com/livekit/agents
- https://docs.livekit.io/agents/logic/turns/
- https://docs.livekit.io/agents/logic/turns/tuning/
- https://github.com/dscripka/openWakeWord
- https://github.com/SYSTRAN/faster-whisper
- https://github.com/MohammedAly22/QwenCleo-ASR

### البحث والذاكرة
- https://github.com/assafelovic/gpt-researcher
- https://github.com/langchain-ai/open_deep_research
- https://github.com/mem0ai/mem0
- https://github.com/getzep/graphiti
- https://github.com/langchain-ai/langgraph

### المستندات والتكاملات
- https://github.com/docling-project/docling
- https://github.com/microsoft/markitdown
- https://github.com/modelcontextprotocol/python-sdk
- https://github.com/duckdb/duckdb
- https://github.com/browser-use/browser-use
- https://github.com/OpenHands/OpenHands

---

## 17. حالة CI وقت البحث

تم فحص آخر تشغيلات GitHub Actions على `main`:
- Quality gates: https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/actions/runs/49117182488
- Gitleaks: https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/actions/runs/49117182456
- Windows validation/build: https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/actions/runs/49116904378

التشغيلات التي ظهرت في بيانات GitHub انتهت بالفشل خلال ثوانٍ، وبيانات الوظائف المتاحة لم تعرض خطوات تنفيذ. لذلك لا يمكن الجزم بسبب الفشل من هذه اللقطة، ولا يجوز اعتبارها نجاحًا أو نسبة الفشل إلى كود معين دون سجلات runner. يجب حل هذه النقطة قبل اعتماد أي دفعة جديدة.

---

**قاعدة دمج نهائية:** لا تدمج ملفات هذا البحث مباشرة إلى `main` على أنها ميزة منفذة. كل مصدر يجب أن يدخل على دفعات صغيرة بملفاته الأصلية وتراخيصه واختباراته، ثم يُكتب Adapter VEIO-native، ثم يربط عبر Luna Gate، ثم يختبر على نظام التشغيل الحقيقي. لا تُعلن الميزة مكتملة قبل هذا الإثبات.
