# مراجعة البدائل الأقوى لملفات LUNA Avatar في VEIO

**التاريخ:** 8 ديسمبر 2026  
**المستودع:** `Abanoub-Nabil-Luna/LUNA-MASTER`  
**فرع العمل:** `feature/luna-human-vrm-avatar`  
**Pull Request:** [#104](https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/pull/104)

## ملخص القرار

تم فحص الملفات التي أنشأناها للأفاتار، ثم البحث عن بدائل أقوى في GitHub وقراءة الملفات الفعلية وتراخيصها. النتيجة ليست نسخ مشروع كامل؛ بل الاحتفاظ بالأجزاء المناسبة من VEIO واستبدال الطبقات الأضعف أو تدعيمها بمكونات أقوى.

المشروع المرجعي الأهم الذي تم الاستفادة من ملفاته هو **silarsis/aiembodied** بترخيص MIT. أما **ChhabraSanyam/Capri** فتمت دراسة تصميمه الطبقي، لكن لم يتم نسخ كوده بسبب ترخيص GPL-3.0.

## الملفات والقرارات

| ملف VEIO | البديل الأقوى الذي تمت مراجعته | القرار |
|---|---|---|
| `modules/core/luna_avatar_behavior.py` | Capri Procedural Animator، وAIEmbodied Idle Scheduler | الاحتفاظ بمحرك LUNA كمصدر سلوك مستقل؛ تدعيم تنفيذ 3D بمحرك idle أقوى بدل استبدال المنطق المتصل بالصوت والمحادثة |
| `modules/core/lok_visual_avatar.py` | AIEmbodied AvatarActor | الاحتفاظ به كـQt fallback خفيف؛ لا ننسخ AvatarActor كاملًا لأنه مرتبط بنظام الغرف والحركة وناقل الأنيميشن الخاص بمشروعه |
| `modules/core/luna_vrm_renderer.py` | Pixiv three-vrm examples and APIs | استخدام المكتبة الرسمية عبر الاعتماديات بدل نسخ ملفات loader أو WebGL من مشروع آخر |
| `modules/core/luna_avatar_display.py` | لا يوجد بديل متوافق مباشرة مع غلاف PySide6 الحالي | الاحتفاظ به كطبقة تكامل تربط fallback و3D وتُبقي واجهة التطبيق ثابتة |
| `tools/luna-vrm-viewer/src/main.js` | AIEmbodied AvatarActor وIdleAnimationScheduler وPoseBlend وJointLimits | تدعيم الرندر بطبقات idle، وحدود المفاصل، ومزج الوضعيات، وإيماءات بشرية؛ مع الاحتفاظ بجسر أحداث VEIO |
| `luna_avatar_behavior.py` + TTS timing | AIEmbodied VisemeDriver | عدم استبدال توقيتات WordBoundary في Edge TTS بمؤشر RMS ذي خمسة مستويات؛ الاحتفاظ بمزامنة الكلمات كمسار رئيسي، والـRMS كخيار تقريبي فقط |
| `main.py` | لا يلزم استبداله؛ واجهة العرض السابقة كانت VisualAvatar | استبدال إنشاء عنصر العرض فقط بـ`LunaAvatarDisplay(BASE_DIR)` مع الحفاظ على محرك LUNA وتوقيتات الصوت من `main` الحالي |
| `tests/test_luna_vrm_renderer.py` | اختبارات AvatarActor في AIEmbodied | إضافة اختبارات مستقلة تناسب مخزن النماذج المحلي وأمان Qt والتكامل الفعلي في VEIO |

## ملفات MIT التي تم نقلها وتكييفها

المصدر: [silarsis/aiembodied](https://github.com/silarsis/aiembodied)  
المراجعة على commit: `70467c88f0a05e1a9b18c2f486613711b38236d0`  
الترخيص: MIT — تم حفظ نصه في `THIRD_PARTY_LICENSES/AIEMBODIED-MIT.txt`.

| الملف الأصلي | ملف VEIO | ما الذي يضيفه؟ |
|---|---|---|
| `app/renderer/src/avatar/pose-blend.ts` | `tools/luna-vrm-viewer/src/aiembodied/pose-blend.ts` | انتقال quaternion ناعم من وضعية الإيماءة إلى الوضعية التالية بدل القفز |
| `app/renderer/src/avatar/joint-limits.ts` | `tools/luna-vrm-viewer/src/aiembodied/joint-limits.ts` | حدود تشريحية لحركة المفاصل، مع مراعاة اختلاف VRM 0 وVRM 1 |
| `app/renderer/src/avatar/animations/index.ts` | `tools/luna-vrm-viewer/src/aiembodied/animations/index.ts` | إنشاء mixer وkeyframe tracks وVRM animation clips |
| `app/renderer/src/avatar/animations/idle-scheduler.ts` | `tools/luna-vrm-viewer/src/aiembodied/animations/idle-scheduler.ts` | طبقات التنفس وإدارة الحركات الهادئة، والتعليق المؤقت أثناء الإيماءات |

تم تكييف استيراد `idle-scheduler.ts` من `./index.js` إلى `./index.ts` حتى يعمل مع Bundler الخاص بـVEIO.

كما تم تكييف أجزاء محددة من `app/renderer/src/avatar/vrm-avatar-helpers.ts` داخل `tools/luna-vrm-viewer/src/main.js`:
- `createRightArmWaveClip`: حركة التحية مع التفريق بين VRM 0 وVRM 1.
- `computeRenderableBounds`: حساب حدود الأجزاء المرئية.
- `suppressOutlierMeshes`: منع الأجزاء الشاردة من إفساد حجم الكاميرا.

هذه المقتطفات موثقة ضمن إشعار MIT نفسه. لم يتم نسخ `AvatarActor.ts` كاملًا.

## تحسينات Pixiv الرسمية

يستخدم عارض VEIO الحزم المثبتة التالية، بدل نسخ مكتبة VRM:

- `three@0.186.0`
- `@pixiv/three-vrm@3.6.1`
- `@pixiv/three-vrm-animation@3.6.1`
- `esbuild@0.25.5` للبناء فقط

مصادرها وتراخيصها موثقة في `THIRD_PARTY_LICENSES/LUNA-VRM-VIEWER-MIT.txt`.

تم ربط `VRMUtils.rotateVRM0` لمعالجة اتجاه نماذج VRM 0، و`VRMUtils.deepDispose` لتنظيف موارد النموذج عند التبديل، مع بناء الحزمة محليًا ومنع CDN والاتصال الخارجي وقت التشغيل.

## مشاريع لم ننسخ كودها

### Capri — GPL-3.0

المستودع: [ChhabraSanyam/Capri](https://github.com/ChhabraSanyam/Capri)

تمت مراجعة:
- `src/avatar/procedural-animator.ts`
- `src/avatar/gesture-router.ts`
- `src/domain/idle-base-gate.ts`
- `docs/animation-clips.md`

الاختيار: الاستفادة من الفكرة المعمارية التي تفصل التنفس والوضعيات والإيماءات وتسمح بانتقالات متعددة الطبقات، لكن عدم نقل أو اشتقاق ملفات GPL-3.0 في VEIO. لا نغيّر ترخيص المنتج كله دون قرار واعٍ.

### AIEmbodied AvatarActor — MIT

الملف `app/renderer/src/avatar/avatar-actor.ts` قوي لكنه يتعامل مع غرف ثلاثية الأبعاد وVRMA registry وanimation bus وroom motion APIs خاصة بمشروعه. نسخ الملف كاملًا سيجلب اعتماديات غير لازمة ويحوّل VEIO إلى بنية غير متوافقة. لذلك تم اختيار الوحدات الأكثر استقلالًا أعلاه.

### AIEmbodied VisemeDriver — MIT

الملف `app/renderer/src/audio/viseme-driver.ts` يعالج RMS ويحوّله إلى مستويات فتح فم مع smoothing. هذا مفيد للصوت الحي الذي لا يملك نصًا أو توقيتًا، لكنه أقل تحديدًا من WordBoundary التي نلتقطها من Edge TTS. لذلك لم نستبدل المسار الموجود؛ يمكن استخدام RMS مستقبلًا للمحادثة الحية أو كـfallback.

## التكامل الفعلي داخل VEIO

التدفق الحالي أصبح:

```text
VEIO Chat / Voice
  -> LUNA behavior engine
  -> AvatarFrame (VRM / ARKit expression channels)
  -> Python Qt fallback OR local VRM renderer
  -> IdleAnimationScheduler (breathing)
  -> JointLimits
  -> PoseBlend
  -> VRM update and Three.js render
```

كما أصبح عارض 3D يدعم:
- ردود فعل متنوعة: greeting, acknowledge, curious, thinking, listen, concerned, apologetic, amused, surprised, encourage.
- تنفس مستمر من طبقة الأنيميشن.
- نظرات وhead turn من محرك LUNA.
- visemes مرتبطة بموضع الصوت الفعلي.
- حدود مفاصل ومزج خروج الإيماءات.
- ضبط حجم النموذج وإخفاء الأجزاء الشاردة.
- تنظيف الخامات والهندسة عند استبدال النموذج.
- فشل WebGL أو تحميل النموذج يرسل الحالة إلى Qt للعودة إلى fallback.

## حدود ما لم يكتمل

1. لا يوجد في المستودع نموذج VRM بشري مرخّص ومناسب للصورة المرجعية؛ يجب استيراد نموذج VRM يملكه المستخدم أو مرخّص للاستخدام.
2. الحزمة `viewer.bundle.js` تُبنى من المصدر بواسطة `tools/build_luna_vrm_viewer.bat` أو Windows CI؛ لا نعتبرها جاهزة قبل نجاح البناء.
3. لا يوجد حتى الآن إثبات تشغيل بصري على جهاز Windows الفعلي ذي 8GB RAM والرسوميات المدمجة.
4. GitHub Actions في آخر المحاولات كان يتوقف قبل تخصيص Runner (`runner_id=0` وبدون خطوات)، لذلك لا توجد نتيجة CI ناجحة مثبتة لهذه الدفعة.

**القرار:** PR #104 مفتوح كـDraft على `feature/luna-human-vrm-avatar`. لم يتم دمجه في `main`. لا يتم الدمج قبل نجاح الاختبارات والبناء وتشغيل نموذج VRM فعلي.
