# مراجعة مصادر GitHub لاختيار أقوى تطويرات أفاتار LUNA

**تاريخ المراجعة:** 10 ديسمبر 2026  
**الفرع المستهدف:** `main`  
**نطاق المراجعة:** خطة الأفاتار ذات الـ14 بندًا، مع التركيز على توافق Windows 10 وذاكرة 8GB ورسوميات مدمجة، وعدم تكرار TalkingHead أو MotionEngine أو ToolAgent الموجودين بالفعل.

## قاعدة العمل الدائمة

قبل إضافة أي محرك أو أداة أو ملف للأفاتار:
1. البحث عن أقوى تطبيقات GitHub الفعلية للوظيفة المطلوبة، وليس الاكتفاء بمشروع واحد.
2. فحص مصدر الكود والترخيص الفعلي والاعتماديات وإصدارات runtime وحجم النماذج ومتطلبات CPU/RAM/GPU.
3. مقارنة المصدر بما هو مدمج في VEIO بالفعل؛ لا نضيف محركًا ثانيًا يؤدي الوظيفة نفسها.
4. اختيار الملفات الصغيرة القابلة للفصل فقط، ثم تكييفها واختبارها مع إصدارات VEIO الحالية.
5. حفظ مصدر كل اقتباس أو تكييف ورقم الإصدار والترخيص في manifest والتراخيص.
6. لا تُعتبر الميزة مكتملة عند مجرد نقل الكود؛ يلزم اختبار تكامل، ثم قبول بصري/عملي على Windows عندما تكون الوظيفة مرئية.

## قيود VEIO التي تحكم الاختيار

- Windows 10، جهاز تطوير بذاكرة RAM مقدارها 8GB ورسوميات مدمجة.
- عارض VEIO الحالي مثبت على TalkingHead v1.7.0 وMotionEngine v2.3.2 وThree.js 0.180.0.
- صفحة الأفاتار مبنية محليًا/offline؛ لا CDN ولا تنزيل نماذج عند التشغيل.
- لدى VEIO بالفعل محرك سلوك مستقل وQt fallback وVRM viewer ووكيل مهام وبوابة صلاحيات مركزية.
- تجنب PyTorch/Transformers أو حزم Electron/Tauri أو محركات 3D إضافية في مسار التشغيل إلا بعد قياس واضح وإثبات الحاجة.

## المصادر التي فُحصت والقرار

### 1. qmisslin/threejs-vr-avatar — Avatar Creator

المصدر: https://github.com/qmisslin/threejs-vr-avatar  
الترخيص: MIT (تم فحص ملف LICENSE).  
المتطلبات المعلنة في وثائق Runtime: Three.js 0.186.1.  
الوظائف ذات الصلة: Two-bone IK للأذرع والأرجل، هدف مستقل لموضع واتجاه اليد، pole targets، تحرير دوران مفاصل الأصابع الخمسة، حفظ Hand Poses، تثبيت الإكسسوارات عبر Anchors، وتحويل/تصدير GLB.

**القرار: أفضل مرجع فني للبند 10 ولتجهيز Rig الشخصية. لا ننقل runtime كاملًا الآن.**

السبب: VEIO مثبت على Three.js 0.180.0؛ المصدر مبني على 0.186.1. النقل المباشر لمتحكمات IK أو runtime يخلق خلط إصدارات وربما تغيّرًا في السلوك. الأفضل هو دراسة خوارزميات Two-bone IK وHandPoseController وAnchorController، ثم تكييف أصغر ما يلزم على نسخة VEIO، مع إبقاء TalkingHead مالكًا لمحرك الحركة الحالي. يمكن استخدام محرر المصدر كأداة إعداد مستقلة إذا أمكن تشغيله دون التأثير على runtime، لكن لا نضيف مشروعًا كاملًا للحزمة النهائية.

المناطق التي يجب مراجعتها قبل التنفيذ:
- `core/IKController.js`
- `core/HandPoseController.js`
- `core/AnchorController.js`
- `core/AssetController.js`
- `docs/RUNTIME.md`

معايير القبول: توافق أسماء العظام مع موديل LUNA المعتمد، حفظ/استعادة وضعيات الأصابع، وضع إكسسوار ثابت باليد، عدم تعارض IK مع MotionEngine، وعدم تغيير إصدار Three.js.

### 2. ekza-space/ekza-studio — Ekza Studio

المصدر: https://github.com/ekza-space/ekza-studio  
الترخيص المعلن في package.json: MIT.  
الحالة التي يذكرها المستودع: Alpha.  
متطلب Node المعلن: >=24.11.0، ويستخدم pnpm/Turborepo وحزم تحرير واختبارات متقدمة.

الوظائف: محرر VRM/GLB، IK، keyframes، Dope Sheet، Graph Editor، وإخراج VRMA/GLB.

**القرار: مرجع لتجربة إعداد وتحريك الشخصية، وليس runtime ولا اعتمادًا حاليًا.**

السبب: Alpha ومتطلب Node أحدث من خط بناء VEIO الحالي (Node 22)، كما أن إدخاله يوسّع سلسلة البناء كثيرًا. نأخذ أفكارًا عن أدوات المعايرة والتحريك إذا احتجناها، لا نضيف monorepo إلى حزمة VEIO.

### 3. M3-org/CharacterStudio

المصدر: https://github.com/M3-org/CharacterStudio  
الترخيص المعلن: MIT.  
المستودع كبير جدًا (GitHub size نحو 480,931 KB في وقت الفحص) ويطلب حزمة أصول منفصلة `loot-assets`; توثيقه يذكر React peer-dependency workaround في التثبيت.

الوظائف: إنشاء وتخصيص شخصيات VRM/GLB، رفع أصول محلية، ألوان، تصدير، وتحسين meshes/texture atlasing.

**القرار: مرجع لأفكار تخصيص المظهر، لا ندمجه داخل VEIO الآن.**

السبب: حجم مصدره والأصول الخارجية واعتماديات واجهة التحرير أكبر من المطلوب، بينما VEIO يحتاج عارضًا خفيفًا وليس محرر شخصيات مستقلًا داخل runtime. نحتفظ بفكرة حفظ presets للمظهر وتصدير نموذج واحد محسّن.

### 4. Jeomon/Windows-Use

المصدر: https://github.com/Jeomon/Windows-Use  
الترخيص: MIT بحسب pyproject وLICENSE المشار إليه في README.  
متطلب Python: >=3.10 وWindows 7–11.  
الوظائف: UI Automation وقراءة accessibility tree وتشغيل النوافذ والنقر والكتابة والتمرير واستخدام أي مزود LLM.

**القرار: مرجع إضافي للبند 9 و14، لا ندمج الوكيل كاملًا.**

السبب: VEIO لديه بالفعل ToolAgent وpywinauto وluna_gate وبوابات موافقات. قائمة اعتماديات Windows-Use تتضمن مكتبات كثيرة لمزودي LLM وخدمات وتتبّع وتحليلات، وهذا يكرر مكونات VEIO ويرفع حمل التثبيت. نراجع طرق UIA والتعامل مع النوافذ فقط عند ظهور فجوة محددة. تبقى كل أفعال الكتابة والنقر داخل بوابة VEIO المركزية.

### 5. OpenAdaptAI/OpenAdapt — Desktop

المصدر: https://github.com/OpenAdaptAI/OpenAdapt  
الحزمة: https://github.com/OpenAdaptAI/OpenAdapt/tree/main/packages/desktop  
الترخيص المعلن: MIT.  
الوثائق الحالية للحزمة تشير إلى Python 3.11/3.12 وواجهة Tauri/React مع محرك محلي.

الوظائف المفيدة: تسجيل خطوات العمل، قبول المستخدم للتسجيل قبل إعادة استخدامه، التحقق من السجل قبل الكتابة، قراءة النتيجة بعد الحفظ، والتوقف عند عدم تطابق الحالة بدل التخمين.

**القرار: نأخذ أنماط التحقق والوقوف الآمن فقط، ولا نضيف تطبيقه أو محركه.**

القيمة المناسبة لـVEIO هي إضافة التحقق قبل/بعد كل خطوة في مسار ToolAgent الحالي، مع إلغاء المهمة وتسجيل النتيجة، لا استيراد واجهة جديدة أو runtime ثانٍ.

### 6. s-soltys/LipSync

المصدر: https://github.com/s-soltys/LipSync  
الترخيص: Unlicense / Public Domain بحسب ملف LICENSE.  
الاعتماد على Three.js المعلن: ^0.184.0.  
الوظيفة: تحليل LPC للصوت وإنتاج فئات viseme في الوقت الحقيقي باستخدام شبكة عصبية صغيرة.

**القرار: مرجع تجريبي اختياري فقط، وليس بديلًا حاليًا لمحاذاة العربية.**

السبب: لا يوجد في المعلومات المفحوصة دليل كافٍ على جودة النطق المصري/العربي أو توافق أسماء القنوات مع قنوات LUNA، وإصداره من Three.js مختلف. يمكن عمل benchmark منفصل لاحقًا بمقاطع مصرية معلومة التوقيت، دون إدخاله في التطبيق قبل إثبات تحسن فعلي.

### 7. tenjerma/tts-avatar

المصدر: https://github.com/tenjerma/tts-avatar  
اعتماديات package.json التي فُحصت: Three.js ^0.180.0، phonemizer، kokoro-js، WebSocket وExpress.  
الوصف يربط IPA phonemes بتحليل طاقة الصوت لتوقيت visemes، ويذكر نموذج Kokoro q8 بحجم تقريبي 88MB.

**القرار: لا ننقل الكود حاليًا.**

السبب: لم يتم العثور على ملف LICENSE في المسار المتوقع خلال هذه المراجعة، لذلك لا نعتبر حق إعادة الاستخدام مثبتًا. كما أن مسار Kokoro/phonemizer قد يضيف تنزيلات وذاكرة وTTS جديدًا، بينما VEIO لديه Edge TTS وتوقيت WordBoundary ومسار WhisperX اختياري. يمكن العودة إليه بعد حسم الترخيص ومقارنة تسجيلات عربية فعلية.

### 8. B-Lounes/ctc-forced-aligner

المصدر: https://github.com/B-Lounes/ctc-forced-aligner  
وصف README: محاذاة عربية لكلمات وحروف النص على نموذج XLS-R/Wav2Vec2 عربي.  
المتطلبات المعلنة: PyTorch وTorchAudio وTransformers.  
حجم النموذج الافتراضي المذكور: نحو 1.2GB.  
**الترخيص الفعلي في LICENSE.md: All Rights Reserved؛ وpyproject يضع LicenseRef-Proprietary.**

**القرار: مستبعد قانونيًا وتقنيًا. لا ننسخ كودًا أو ملفات منه.**

السبب القانوني كافٍ وحده لمنع الاستيراد. إضافة لذلك، اعتماده على Torch ووزن 1.2GB لا يناسب تشغيل VEIO الافتراضي على جهاز 8GB. يمكن دراسة المفهوم العام للمحاذاة العربية من المراجع العامة، لكن ليس إعادة استخدام هذا المستودع.

### 9. whitphx/realtime-interactive-avatar-lam

المصدر: https://github.com/whitphx/realtime-interactive-avatar-lam  
المراجعة البحثية تذكر نماذج Gaussian avatar وAudio-to-ARKit ومسرّع A100 في بعض المسارات.

**القرار: مستبعد من runtime لجهاز التطوير الحالي.**

السبب: متطلبات GPU والنماذج أعلى بكثير من جهاز VEIO المستهدف، كما أن تبديل TalkingHead/MotionEngine الحالي بمنظومة Gaussian كاملة يفتح مشروع ترحيل منفصلًا بدل إكمال الأفاتار.

## خريطة تطبيق نتائج البحث على خطة الـ14 بندًا

| البنود | الأساس الحالي | المرجع الأفضل الذي سنستخدمه عند الحاجة | القرار |
|---|---|---|---|
| 1–4 التعبير والحركة والـIdle | MotionEngine 2.3.2 + LunaAvatarBehaviorEngine | MotionEngine الحالي؛ Ekza كمرجع إعداد فقط | لا محرك ثانٍ |
| 5 و13 الصوت والشفاه | Edge TTS WordBoundary + WhisperX اختياري | قياس LipSync وArabic alignment قبل التغيير | لا نموذج إضافي افتراضيًا |
| 6–7 الشخصية والعارضات | TalkingHead + VRM + Qt | Avatar Creator / Ekza / CharacterStudio لأدوات التأليف | تحسين الموديل لا تبديل runtime |
| 8 الرفيقة العائمة | LunaAvatarCompanion | الموجود في VEIO | استكمال Windows acceptance |
| 9 و14 الشاشة والكمبيوتر | pywinauto UIA + ToolAgent + luna_gate | Windows-Use وOpenAdapt patterns | تحسين التحقق، لا وكيل جديد |
| 10 الأشياء الافتراضية | virtual-props.js + TalkingHead IK | Avatar Creator: HandPose/Anchors/IK | أولوية تكيفية عالية بعد تثبيت Rig |
| 11 غرفة التحكم | HolographicControlRoom Qt | تصميمات لوحة تحكم خفيفة | تطوير تدريجي داخل Qt |
| 12 الشخصية والذاكرة | SemanticMemory + review/export APIs | OpenAdapt lessons for audit; existing memory engine | إكمال دورة الشخصية والخصوصية |

## ما تم تطبيقه من البحث على main

بعد فحص Avatar Creator، تم تطبيق نمط المعايرة per-prop/per-hand داخل VEIO دون نسخ ملفات المصدر الخارجية أو تغيير إصدار Three.js:

- `modules/avatar3d/src/virtual-prop-calibration.js`: schema إصدار 1، بأوضاع مستقلة للهاتف والتابلت والكوب والقلم ولكل يد.
- `modules/avatar3d/src/virtual-props.js`: استخدام إعدادات الموضع والدوران وهدف IK، مع تراجع للمعايرة السابقة عند فشل IK.
- `modules/avatar3d/src/main.js`: حفظ محلي اختياري عبر WebEngine localStorage وجسر `window.VEIOAvatar`.
- `modules/avatar3d/index.html` و`src/style.css`: لوحة «ضبط القبضة» بمدخلات X/Y/Z وتجربة وإعادة ضبط.
- `src/virtual-prop-calibration.test.js` و`src/virtual-props.test.js`: اختبارات schema والحدود والتطبيق والتراجع.

هذه **معايرة أولية قابلة للتعديل** وليست اعتمادًا بصريًا للقبضة. يلزم اختبارها على موديل LUNA النهائي للتأكد من وضع الأصابع والرسغ والتصادم ومدى الذراع. لم يتم رفع موديل أو ملف أصول جديد، ولم تتم إضافة dependency أو ترقية Three.js.

التحقق الآلي: تشغيل Actions رقم [48552534505](https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/actions/runs/48552534505) أنهى مهمتي Windows وUbuntu بالفشل قبل تخصيص Runner؛ بيانات الوظائف أعادت `steps=null` و`logs_url=null`. لذلك لم يبدأ الاختبار أو البناء، ولا تُسجل هذه المحاولة كنتيجة نجاح أو فشل للكود.

## ترتيب التنفيذ بعد هذه المراجعة

1. إغلاق فجوة التحقق والبناء على Windows وتحديث حالة الاختبارات دون اعتبار غياب Runner نجاحًا أو فشلًا للكود.
2. اعتماد/تثبيت موديل LUNA النهائي ثم تجهيز معايرة الوجه والجفون والعينين والجسم.
3. تطوير معايرة اليد والإكسسوارات باستخدام أنماط HandPose/Anchors من Avatar Creator، مع الحفاظ على Three.js 0.180.0.
4. تقوية دورة الكمبيوتر: خطة → موافقة → تنفيذ → تحقق قبل/بعد → إلغاء/توقف آمن → تقرير.
5. مقارنة صوت عربية مصرية حقيقية بين WordBoundary وWhisperX والمسارات الخفيفة قبل أي اعتماد جديد.
6. تطوير تخصيص المظهر وغرفة التحكم والذاكرة بدون إضافة محركات كبيرة.
7. اختبار الحزمة الكاملة على Windows 10 والجهاز ذي 8GB RAM والجرافيكس المدمج.

## ضوابط تمنع التراجع

- لا نضيف CTC Forced Aligner المشار إليه أعلاه بسبب All Rights Reserved.
- لا نضيف إصدار Three.js 0.184/0.186 إلى VEIO لمجرد أن مشروعًا خارجيًا يستخدمه.
- لا ننقل LLM provider أو agent من Windows-Use أو OpenAdapt عندما يكون لدى VEIO بديل قائم.
- لا نعتبر اختبارًا لم يبدأ بسبب GitHub Runner نتيجة اختبار.
- لا ندّعي أن الإمساك أو الصوت العربي أو فهم الشاشة مكتمل قبل اختبار بصري/صوتي end-to-end.
- لا نُدرج أي موديل أو أصول شخصية دون إثبات حقوق الاستخدام وإمكانية إعادة التوزيع.

---
**آخر تحديث للبحث:** 10 ديسمبر 2026.
