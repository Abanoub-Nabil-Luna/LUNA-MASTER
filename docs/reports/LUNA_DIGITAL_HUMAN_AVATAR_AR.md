# محرك السلوك الطبيعي للأفاتار LUNA

## الهدف

هذه الإضافة تفصل **سلوك LUNA** عن **طريقة رسم الأفاتار**. بدل ربط التعبيرات بحركات ثابتة داخل واجهة Qt، أصبح لدى LUNA محرك مستقل ينتج حالة تعبير وحركة قابلة للاستهلاك بواسطة أكثر من Renderer.

## ما أُضيف

- `modules/core/luna_avatar_behavior.py`
  - محرك Python خفيف بلا Qt أو GPU أو اتصال شبكة.
  - رمش غير منتظم مع احتمالية رمشة مزدوجة.
  - نظرات وسكّادات عين صغيرة ومتغيرة زمنيًا.
  - حركات دقيقة للرأس أثناء فترات الهدوء.
  - تنفس وحركة جسم بسيطة.
  - تعبيرات أساسية وردود فعل يمكن مقاطعتها واستبدالها.
  - تلاشي تدريجي للتعبير بدل التبديل الفجائي.
  - استقبال visemes مثل `aa`, `ih`, `ee`, `oh`, `ou` أو مستوى صوت RMS كحل احتياطي.
  - تحويل توقيتات WordBoundary من Edge TTS إلى أحداث viseme بالمللي ثانية، مع تقسيم تقريبي لأحرف العلة داخل الكلمة.
  - إنشاء توقيت تقريبي من النص ومدة التشغيل لمحركات TTS المحلية التي لا توفر حدود الكلمات.
  - إخراج قنوات متوافقة مع أسماء تعبيرات VRM 1.0 وقنوات ARKit blendshapes.
  - قناة `custom_expressions` للتعبيرات التي تحتاج أسماء/خرائط مخصصة في نموذج LUNA.

- `modules/core/lok_visual_avatar.py`
  - يظل واجهة Qt الحالية كـ fallback خفيف.
  - أصبح يملك نسخة من محرك السلوك ويحدّثها مع كل إطار.
  - يحول جزءًا من مخرجات ARKit إلى Pose الحالي حتى تظهر التعبيرات والنظرات على الأفاتار القديم.
  - يوفر واجهات عامة للتعبير وردود الفعل وتحديد هدف النظر والـvisemes ومستوى الصوت.
  - يوفر `behavior_frame` كقاموس JSON-friendly لربط Renderer ثلاثي الأبعاد مستقبلًا.
  - مسار تشغيل الصوت يمرر توقيتات Edge TTS إلى الأفاتار، ويحدّث viseme حسب موضع الصوت الجاري تشغيله.

- `main.py`
  - يرسل نص المستخدم إلى محلل المشاعر المحلي الموجود بالفعل للحصول على إشارة بصرية منخفضة الثقة فقط.
  - يعرض LUNA رد فعل acknowledgment خفيفًا بعد وصول الرد.
  - فشل نظام الأفاتار لا يوقف إرسال الرسالة أو مسار الرد.

- `tests/test_luna_avatar_behavior.py`
  - يختبر عقود الإخراج، التلاشي، الثقة المنخفضة، النظر، ردود الفعل، الرمش، visemes، حالات offline، حدود القيم، وربط Qt بالمحرك.

## تدفق التكامل الحالي

```text
User message
  -> existing local text emotion cue (low confidence)
  -> VisualAvatar.observe_user_text()
  -> LunaAvatarBehaviorEngine.set_emotion() / trigger_reaction()
  -> AvatarFrame
  -> current Qt Pose adapter
  -> existing QPainter fallback avatar

LUNA response
  -> on_ai_reply()
  -> VisualAvatar.react("acknowledge")
  -> LunaAvatarBehaviorEngine
  -> AvatarFrame
  -> renderer
```

## واجهة المحرك

```python
from luna_avatar_behavior import LunaAvatarBehaviorEngine

behavior = LunaAvatarBehaviorEngine()
behavior.set_state("listening")
behavior.set_emotion("curious", intensity=0.5, confidence=0.8, duration=2.5)
behavior.set_attention_target(0.4, -0.1)
behavior.set_viseme("aa", 0.65)

frame = behavior.step(1 / 60)
payload = frame.to_dict()

# Renderer contract:
# payload["vrm_expressions"]
# payload["custom_expressions"]
# payload["arkit_blendshapes"]
# payload["look_at"]
# payload["head_rotation"]
# payload["body_motion"]
```

داخل التطبيق الحالي:

- `ev_avatar.set_emotion(...)`
- `ev_avatar.react(...)`
- `ev_avatar.set_attention_target(x, y)`
- `ev_avatar.set_viseme(name, weight)`
- `ev_avatar.set_audio_level(rms)`
- `ev_avatar.behavior_frame`

## طبقة العرض البشري ثلاثي الأبعاد — تم تجهيزها على فرع العمل

أضيفت طبقة عرض محلية اختيارية باستخدام Three.js و`@pixiv/three-vrm`، وربطت بواجهة VEIO من خلال `LunaAvatarDisplay`. لم يعد المطلوب بناء Renderer من الصفر؛ أصبح لدينا مصدره وأداة بنائه وتدفق استيراد نموذج VRM.

الطبقة الحالية تشمل:
- `modules/core/luna_avatar_display.py`: واجهة موحدة تحافظ على API الأفاتار الحالي وتبدّل بين Qt fallback وVRM.
- `modules/core/luna_vrm_renderer.py`: استيراد VRM محلي، فحص GLB وامتدادات VRM والهيكل البشري، منع المراجع الخارجية، تخزين خاص، وQWebEngine host.
- `tools/luna-vrm-viewer/src/main.js`: WebGL رخيص الطاقة، تحميل VRM، إدارة الحركة، ردود الفعل، تنظيف النموذج، وحدود المفاصل.
- `assets/luna_avatar/index.html`: صفحة محلية مع CSP دون CDN.
- `tools/build_luna_vrm_viewer.bat`: بناء الحزمة المحلية.
- `tests/test_luna_vrm_renderer.py`: اختبارات فحص النموذج وتخزينه وأمان العرض والتكامل.

تمت مراجعة وتنفيذ تحسينات أقوى من GitHub؛ راجع [تقرير مقارنة المصادر والملفات الأقوى](LUNA_AVATAR_UPSTREAM_REVIEW_AR.md) للاطلاع على أسماء الملفات والتراخيص والقرارات.

## حدود النسخة الحالية — مهم

**محرك السلوك والـRenderer أصبحا موجودين في فرع العمل، لكن LUNA البشرية لم تظهر بعد في التطبيق.** المستودع لا يحتوي على ملف شخصية VRM/GLB بشري مهيأ للأنيميشن، والصورة المرجعية المرسلة صورة ثابتة وليست rigged 3D model.

لاستخدام الشخصية البشرية فعليًا يلزم:
1. ملف VRM 0.x أو VRM 1.0 واحد ذاتي الاكتفاء، بملامح وجه قابلة للتحريك وهيكل Humanoid سليم، ومرخّص للاستخدام.
2. بناء `assets/luna_avatar/viewer.bundle.js` من المصدر عبر `tools/build_luna_vrm_viewer.bat` أو خطوة Windows CI.
3. تثبيت QtWebEngine المتوافق مع PySide6 ووجود WebGL يعمل على الجهاز.
4. استيراد ملف VRM من قائمة الأفاتار داخل VEIO. يحفظ VEIO النموذج محليًا تحت `lok_data/avatar_models/` ولا يرفعه إلى GitHub أو خدمة خارجية.

العارض يحدّ العرض إلى 24fps وpixel ratio 1، ويستخدم طبقة fallback خفيفة عندما يفشل WebGL أو تحميل النموذج. لم يتم التحقق بصريًا على Dell Latitude E7450 بعد.

## مزامنة الفم

Edge TTS WordBoundary يوفر توقيت كلمة، وليس phoneme alignment دقيقًا. نقسم توقيت الكلمة إلى visemes تقريبية باستخدام أحرف العلة العربية/الإنجليزية. لذلك حركة الفم مرتبطة زمنيًا بالكلام، لكنها لا تدّعي مطابقة صوتية/فونيمية دقيقة. مزودات TTS المحلية التي لا توفر توقيتًا تحصل على timeline تقريبي من مدة الصوت.


## الاختبارات وحالة التحقق

- `tests/test_luna_avatar_behavior.py`: اختبارات محرك السلوك وتوقيتات viseme وربط Qt.
- `tests/test_luna_vrm_renderer.py`: اختبارات صيغة VRM 0.x وVRM 1.0، الهيكل البشري، منع المراجع الخارجية، التخزين المحلي، واختبارات مصدر تكامل العارض.
- `windows-build.yml`: يبني حزمة Three.js/VRM في Windows قبل PyInstaller.

لم يتم الادعاء بنجاح الاختبارات أو البناء. GitHub Actions في المحاولات المتاحة كان يتوقف قبل تخصيص Runner؛ لذلك ما زال اختبار البناء وتشغيل النموذج على Windows مطلوبًا.

## المصادر والتراخيص

- تم نقل وحدات محددة من AIEmbodied بترخيص MIT، مع الاحتفاظ بإشعار المصدر في `THIRD_PARTY_LICENSES/AIEMBODIED-MIT.txt`.
- تم استخدام الحزم الرسمية `three` و`@pixiv/three-vrm` و`@pixiv/three-vrm-animation` بترخيص MIT، مع حفظ إشعاراتها في `THIRD_PARTY_LICENSES/LUNA-VRM-VIEWER-MIT.txt`.
- تمت دراسة Capri بترخيص GPL-3.0، ولم يتم نقل كوده.
- تفاصيل الملفات التي تمت مقارنتها أو نقلها أو رفضها موثقة في [تقرير مراجعة المصادر الأقوى](LUNA_AVATAR_UPSTREAM_REVIEW_AR.md).


## نموذج اختبار مرخّص مقترح — غير مضمن في VEIO

وجدت عينة مناسبة لاختبار الاستيراد والتوافق مع VRM 0.x قبل تصميم شخصية LUNA النهائية:

- الملف: [HairSample_Female.vrm](https://github.com/madjin/vrm-samples/blob/master/vroid/beta/HairSample_Female.vrm)
- الحجم من ملف GitHub: 17,518,216 بايت.
- الترويسة الفعلية: GLB 2.0، وطول الملف يطابق الطول المعلن.
- فحص JSON في الملف: امتداد VRM 0.x، وعدد 124 عقدة، و54 سجل عظمة بشرية تشمل `hips` و`head` مع مراجع عقد صالحة، و15 مجموعة Blend Shape، و25 صورة وBuffer واحد دون مراجع URI خارجية.
- بيانات الملف المضمنة تسجل `licenseName = CC0`. وتدرج صفحة VRoid الرسمية `HairSample_Female` صراحة ضمن نماذج CC0. هذه العينة مناسبة لاختبار مسار الاستيراد فقط، وليست تصميم LUNA النهائي ولا تشبه الصورة المرجعية بالضرورة.

لم أضمّن ملف الـ17.5MB في مستودع VEIO أو حزمة التطبيق؛ يظل اختياريًا للاختبار المحلي، وتبقى شروط الترخيص المعتمدة هي صفحة VRoid الرسمية لا مجرد وصف مستودع المرآة.

كما أصبح `VrmModelInfo` يحفظ اسم الترخيص ورابطه ورابط الترخيص الإضافي ومعلومات حقوق النشر بدل الاحتفاظ بالرابط فقط.

## آخر مراجعة فنية

أضيفت فحوصات وإصلاحات تركز على سلوك الإنسان الطبيعي وموثوقية استيراد النموذج:
- استخدام رقم مراجعة لكل ملف VRM جديد مع generation token في JavaScript لمنع نتائج التحميل القديم من استبدال النموذج الأحدث.
- تخزين النموذج تحت بيانات المستخدم إذا كان مجلد التثبيت للقراءة فقط.
- المحافظة على تفضيل متابعة المؤشر عند الرجوع من عرض 3D إلى الأفاتار الخفيف.
- منع مضاعفة إغلاق العينين أو اتجاه النظر عندما يتولى VRM LookAt إدارة العينين.
- إبقاء طبقة التنفس فعالة أثناء إيماءات الرأس والجسم، وإضافة حركة كتفين صغيرة من محرك LUNA.
- تجاهل الأجزاء المخفية عند حساب حدود النموذج والكاميرا.

يوجد حاليًا **34 اختبارًا** معرفًا في `tests/test_luna_vrm_renderer.py`، لكن لا توجد نتيجة تنفيذ ناجحة لها بعد. فحص صياغة ملف JavaScript نجح بعد تغييرات العارض، وهذا لا يعوّض تنفيذ حزمة npm أو اختبارات Python.

آخر تشغيل موثق على الرأس الحالي هو GitHub Actions run **#1209**. فشل Job الاختبارات قبل تخصيص Runner (`runner_id=0`, اسم Runner فارغ، وقائمة الخطوات فارغة)، وتخطّى Job التغليف. تكررت النتيجة نفسها في المحاولات الأخيرة؛ لم تُنفّذ الاختبارات أو بناء Windows. هذا عطل تخصيص Runner وليس نتيجة فشل assertion داخل الاختبارات.

أضيف وضع ذاكرة أخف: الرجوع إلى Qt fallback يوقف العارض ويفرغ نموذج 3D وموارده، مع الاحتفاظ بملف VRM محليًا وإتاحة استعادته من قائمة الأفاتار. إزالة النموذج تمسح الملف وتفرغه من الذاكرة. كما تم توصيل حركة الكتفين، ومنع ازدواج الرمش والنظر، وإبقاء التنفس أثناء الإيماءات.

**حالة الدمج:** PR #104 ما زال Draft ومفتوحًا على `feature/luna-human-vrm-avatar`، ولم يُدمج في `main`. ولا يزال نموذج VRM بشري مرخّص ومجهز للتحريك مطلوبًا قبل التحقق البصري النهائي.


# توحيد TalkingHead وVRM وQt — 9 ديسمبر 2026

## البنية الناتجة

لم يتم حذف عارض VRM الذي أُضيف إلى `main` في PR #104. أصبح `LunaAvatarDisplay` واجهة موحدة فوق ثلاثة أوضاع: TalkingHead مع Rocketbox GLB كشخصية بشرية افتراضية، واستيراد VRM محلي اختياري، وQt painter خفيف كـfallback عند تعذر WebEngine أو WebGL.

الأوضاع الثلاثة تستخدم كائن `VisualAvatar` واحدًا لمحرك السلوك. لا يتم إنشاء محرك عاطفة أو إيماءات جديد عند تبديل الـRenderer. يمرر محرك السلوك FACS/ARKit/Oculus visemes والنظرة والرمش والإيماءات إلى العرض النشط.

## أصل نموذج GLB الافتراضي

النموذج هو Microsoft Rocketbox `Female_Adult_07` المحوّل إلى GLB في مشروع `927tanmay/react-ai-voice-avatar`، مع ترخيص MIT موثق في `assets/avatars/LICENSE.md` لذلك المشروع. المصدر مثبت على commit `fc1398c2f8ba600c3676a5277684ed4f3e2731d7` وبصمة Git blob `41e05337ee06a1b12dc9e76ecce07508ea7fdd1a`.

فحص ملف GLB الفعلي أظهر 52 قناة ARKit و15 قناة Oculus viseme، و82 عقدة، وهيكلًا بشريًا مع skin joints المطلوبة. سكربت التحضير يعيد تسمية عقد الجذر والعينين فقط لتطابق TalkingHead، ثم يتحقق من الجذر والـskin وجميع morph targets. حجم المصدر نحو 4.48 MB.

## دورة البناء والحزمة

لا نضع GLB الخام في Git. عند أول بناء، يجلب `modules/avatar3d/scripts/prepare-luna-model.mjs` الملف المثبت ويتحقق من الحجم وبصمة Git SHA1، ثم يحفظ cache محليًا في `modules/avatar3d/assets/LUNA.glb` (مستبعد من Git). Vite يضمّنه داخل `modules/avatar3d/dist/index.html`؛ بعد ذلك يعمل داخل حزمة Windows محليًا دون CDN أو تنزيل عند التشغيل.

يجب أن تضمّن حزمة PyInstaller صفحة TalkingHead المبنية وملف FACS JSON الذي يقرأه محرك Python، مع الإبقاء على أصول عارض VRM القديم. يختبر Windows workflow اختبارات Vitest وPython والبناء والتحقق من هذه الملفات.

## الحدود المتبقية

- دعم مزامنة الفم بالعربية لا يزال تقريبيًا؛ وحدات TalkingHead المرفقة لا تتضمن Arabic phonemizer.
- لم يتم بعد قياس الأداء على جهاز Windows المستهدف أو اختبار النموذج داخل EXE مبني فعليًا.
- لا تُعتبر المرحلة مغلقة قبل نجاح Windows Actions على Runner فعلي واختبار تشغيل الحزمة.


---

# وضع LUNA العائمة على سطح المكتب — 9 ديسمبر 2026

تم ربط نافذة سطح المكتب العائمة بالتطبيق الرئيسي في `modules/core/luna_avatar_companion.py`:

- إغلاق نافذة VEIO الرئيسية بزر X أو Alt+F4 لا ينهي العملية؛ يتم إخفاء مساحة العمل ونقل نفس `LunaAvatarDisplay` إلى نافذة شفافة بلا إطار، قابلة للسحب، ودائمة فوق النوافذ افتراضيًا.
- أيقونة Windows System Tray تسمح بفتح VEIO، إظهار LUNA أو إخفائها، تفعيل/إيقاف Always on top، وإنهاء VEIO بالكامل.
- نافذة LUNA نفسها تحتوي على فتح، إخفاء، وخروج كامل.
- عند عدم توفر System Tray، يتم تعطيل الإخفاء مع بقاء زر الفتح والخروج؛ لا تختفي الشخصية بلا وسيلة لاستعادة التطبيق.
- التفضيل `avatar_always_on_top` يُحفظ في حالة الإعدادات.
- تم تعطيل الإنهاء التلقائي عند إغلاق آخر نافذة عبر `setQuitOnLastWindowClosed(False)`، وربط تنظيف الـTray والنافذة بـ`aboutToQuit`.
- لا توجد نسخة WebEngine أو موديل GLB ثانية؛ نفس الأفاتار ينتقل بين الواجهة الرئيسية والنافذة العائمة.

تمت إضافة سبعة اختبارات تكامل في `tests/test_luna_avatar_companion.py` وإضافة الملف والوحدة إلى Ruff checks في Windows workflow.

## حالة التحقق

أحدث تشغيل بعد إضافة هذه الميزة هو GitHub Actions run `48323147760` على commit `468473b7f4e5dbc3cd94e2f719181c52b483c31d`. انتهت وظيفة الاختبارات بالفشل قبل أن تسجل أي خطوة (قائمة الخطوات فارغة)، ووظيفة التغليف تم تخطيها. لذلك لم يتم إثبات تشغيل PySide أو Tray أو نافذة LUNA فعليًا على Windows بعد.


## تحديث البنود 5–7 — 11 ديسمبر 2026
- **Lip-sync العربي:** أضيف تقسيم التوقيت للحرف المشكول بين الشكل الساكن والحركة القصيرة، مع إبقاء Edge TTS WordBoundary كمسار فوري. ما زال التقريب الحرفي هو fallback للنص غير المشكول. لا يوجد ادعاء بمحاذاة فونيمية دقيقة.
- **اختيار النماذج:** أصبح اختيار GLB/VRM من حوار واحد؛ VRM يمر عبر التحقق والتخزين الحاليين، وGLB يُقرأ محليًا ويُرسل كبايتات إلى صفحة TalkingHead المحلية بحد 10 MiB. آخر اختيار يستعاد محليًا.
- **النافذة العائمة:** موضع محفوظ، حصر داخل الشاشات المتاحة، والتقاط اختياري للحواف عبر Tray أو القائمة السياقية.
- أضيفت اختبارات مصدرية ووظيفية للبنود. لم أجد تشغيل CI بدأ الاختبارات بعد؛ بيانات التشغيل الحالية تعكس عدم تخصيص Runner. القبول البصري يحتاج تشغيل Windows مع صوت عربي وموديل فعلي وعدة شاشات.
