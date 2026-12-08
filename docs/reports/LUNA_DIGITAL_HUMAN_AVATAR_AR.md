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

## حدود النسخة الحالية — مهم

هذه الدفعة **لا تحول الصورة المرجعية إلى إنسان ثلاثي الأبعاد**. الصورة المرفقة صورة ثابتة وليست نموذجًا ثلاثي الأبعاد مهيأً للتحريك. كما أن الأفاتار المرئي الحالي ما زال رسمة Qt خفيفة؛ هذه الدفعة تربطه بمحرك سلوك أقوى وتجعل المحرك جاهزًا لتغذية نموذج بشري ثلاثي الأبعاد لاحقًا.

لكي تظهر LUNA كإنسانة هولوجرافية مثل الصورة، ما زالت هناك حاجة إلى:

1. نموذج VRM أو GLB بشخصية أصلية مرخّصة، بهيكل عظمي ووجه blendshapes مناسب.
2. Renderer ثلاثي الأبعاد متوافق مع بيئة VEIO على Windows، مع فحص وجود Qt WebEngine أو اختيار بديل مناسب قبل اعتماده.
3. خريطة تربط قنوات VRM/ARKit/التعبيرات المخصصة بتعبيرات وجه النموذج نفسه.
4. تحسين المحاذاة من تقسيم حروف العلة داخل توقيت الكلمة إلى phoneme alignment أدق. النسخة الحالية تعتمد على توقيتات الكلمات في Edge TTS مع heuristic للأحرف، وعلى توقيت تقريبي للمحركات المحلية.
5. اختبار أداء renderer على جهاز 8GB RAM ورسوميات مدمجة، مع إيقافه تلقائيًا أو استخدام fallback عند ضعف الأداء.

لا تضف نموذجًا عشوائيًا أو ملفًا غير مرخّص. يجب أن يتوافق النموذج مع الشكل المرجعي قدر الإمكان، أو يُنشأ كتصميم أصلي، وأن تكون كل ملفات النموذج وخاماته وتراخيصه موثقة.

## الاختبارات

الاختبارات الجديدة موجودة في `tests/test_luna_avatar_behavior.py`. نجاحها محليًا أو عبر CI لم يُفترض مسبقًا؛ يظل نجاح التشغيل الفعلي على Windows وظهور نموذج 3D شرطًا مستقلًا عن نجاح اختبار محرك السلوك.

## المصدر والتراخيص

لم يتم نسخ كود Renderer خارجي في هذه الدفعة. صيغة أسماء القنوات مستوحاة من معايير VRM وARKit، ويجب الاحتفاظ بتوثيق هذه المعايير عند إكمال Renderer.
