# تقرير تحويل مرشح Attractor Mechanic إلى LUNA — 12 ديسمبر 2026

> النطاق: تنفيذ مسار تحويل المرشح الأول للشخصية (CC0) من FBX إلى GLB متوافق مع عقد VEIO الصارم، والتحقق الهيكلي الكامل.
> القاعدة الحاكمة: التحقق الهيكلي لا يعني القبول البصري ولا استبدال الموديل الافتراضي؛ كلاهما متبقٍ ويتطلب Windows.

## 1. البيئة والأدوات

- Blender 4.5.17 LTS headless (Linux) مع مكتبات X11/EGL محلية للاستيراد والتصدير فقط.
- Node 22 لمحسّن الـmorphs والمُقلّم والفاحص الصارم.
- المصدر المثبت: `s0ck3t/VideoIntoBlenderModel` بـcommit `c1f1fa8f01524d60197c4d65306349e266d339cb`، مُتحقق منه ببصمة Git blob SHA-1 لكل أصل:

| الأصل | الحجم | Git blob SHA-1 |
|---|---|---|
| `attractor_mechanic_tpose.fbx` | 21,690,956 | `611c60c0fca0fcc0b4dae0b7a12cc6fdce85602e` ✅ |
| `attractor_mechanic_tpose.png` | 17,261,422 | `76fd605c8f0b157b70389f1ba53b3837b195a231` ✅ |

الترخيص: CC0-1.0 بحسب سجل تراخيص المشروع الأصلي (`assets/licences.json`).

## 2. نتائج المسار خطوة بخطوة

| الخطوة | الأداة | النتيجة |
|---|---|---|
| 1. فحص FBX للقراءة فقط | `inspect-metaperson-fbx.py` | شبكة واحدة + هيكل واحد؛ **52/52 ARKit** على أفضل شبكة وجه؛ 0/15 visemes (تُبنى من وصفات ARKit في التحويل) |
| 2. معاينة مرندرة | `render-fbx-preview.py` | **نُفذت في 13 ديسمبر 2026 على بيئة هيدليس Linux بـbpy 5.0.1** بعد إصلاحين في السكربت (البند 14 أدناه). الناتج: `docs/reports/assets/LUNA_ATTRACTOR_PREVIEW_2026-12-13.png` (900×1100، 1.1MB، الشخصية واقفة ومعرونة). القبول البصري الرسمي على Windows يظل قائمًا عبر `LUNA_CHARACTER_DECISION_SESSION_AR.md` |
| 3. تحويل إلى GLB خام | `convert-attractor-to-luna.py` | نجح؛ 13.21 MiB خام؛ لم يُعدَّل ملف المصدر (SHA-256 قبل/بعد مطابق) |
| 4. تحسين sparse للـmorphs | `sparsify-morph-targets.mjs` | Blender 4.5 يصدّر الـmorphs sparse أصلًا — أُضيف pass-through يوثق `alreadySparseCount: 67` دون تحويل |
| 5. تكميم خامات الجلد | `quantize-luna-skin-attributes.mjs` (جديد) | `WEIGHTS_0` من Float32 VEC4 إلى UNSIGNED_BYTE normalized، و`TEXCOORD_0` من Float32 VEC2 إلى UNSIGNED_SHORT normalized؛ توفير 2,821,664 بايت |
| 6. عقد VEIO الصارم | `validate-luna-final-model.mjs` | **`valid: true` — 9.90 MiB داخل سقف 10 MiB** |

## 3. نتيجة الفحص النهائي على المرشح `LUNA-Attractor.glb`

- 67 هدف شكلي على شبكة الوجه: 52 ARKit + 15 Oculus visemes، **صفر قنوات ناقصة أو عديمة التشوه أو غير قابلة للفحص**.
- `targetLayoutValid: true` و`skinnedOnCompleteHumanoid: true` و`hasCompleteSkin: true` و`hasBreathingSupport: true` و`hasEyeControl: true`.
- القنوات البصرية للعيون (8 قنوات eyeLook) مشوهة فعلًا.
- 52 مفصلًا في الـskin الواحد، وعظام 30 أصبعًا من المصدر تدعم التقاط الأشياء الافتراضية (المرحلة 4).

## 4. المشكلة الحجمية وحلها

الخام (13.21 MiB) تجاوز سقف VEIO (10 MiB) رغم أن الخامة مقلصة أصلًا إلى 1024px (1.86 MiB PNG). التوزيع أظهر أن الشبكة نفسها هي الثقيل (176,354 رأسًا بعد مضاعفة فواصل الـUV والـnormals عند التصدير؛ المصدر 28,607 رأسًا)، وأكبر بندين قابلين للتقليص قانونيًا:

| البند | قبل | بعد | التوفير |
|---|---|---|---|
| `WEIGHTS_0` | 2,821,664 (FLOAT VEC4) | 705,416 (UNSIGNED_BYTE normalized) | 2,116,248 |
| `TEXCOORD_0` | 1,410,832 (FLOAT VEC2) | 705,416 (UNSIGNED_SHORT normalized) | 705,416 |

كلا النوعين مقبول في مواصفة glTF 2.0 الأساسية لهذين الـattribute تحديدًا (لا يحتاج KHR_mesh_quantization)، وthree.js/GLTFLoader يقرأهما ناتجًا. العقد الصارم لم يُمس: POSITION وأهداف الـmorphs لم تُغيَّر. ثلاث مكونات UV فقط كانت خارج [0,1] بفارق ≤ 1.13e-5 (أقل من 0.01 بكسل) وقرُبت إلى 1 مع توثيق العدد في التقرير.

## 5. تغييرات الكود في هذا الفرع

1. **`modules/avatar3d/scripts/quantize-luna-skin-attributes.mjs` (جديد):** يقلّم خامات الجلد، يعيد بناء الـbuffer مضغوطًا، يرفض UV متجدد خارج [0,1]، ويفحص العقد الصارم والميزانية قبل الكتابة. مع تقرير JSON.
2. **`modules/avatar3d/scripts/sparsify-morph-targets.mjs`:** pass-through لملفات Blender 4.5 التي تخرج sparse أصلًا (كان يرمي «Morph accessor must be dense Float32 VEC3» — المسار لم يكن مُشغلًا فعليًا من قبل لأن CI محجوب).
3. **`tools/run-attractor-conversion.ps1`:** المسار صار 6 خطوات بإضافة التكميم بين التحسين والفحص.
4. **`modules/avatar3d/src/luna-skin-quantize.test.js` (جديد):** 4 اختبارات (تكميم صحيح وجمع الأوزان 255، رفض UV متجدد، idempotency، تمرير sparse).

نتائج الاختبارات: **22 ملفًا / 303 اختبار JS ناجحة** (كانت 299).

## 6. ما لم يُثبت بعد (المتبقي للقبول)

- **القبول البصري للشخصية**: هل مظهر Attractor Mechanic يطابق هوية LUNA في `LUNA_CHARACTER_RECIPE.json` (بشرة زيتونية، عيون عسلية، شعر بني إسبرسو، بلوزة وتنورة)؟ هذا قرار مالك على Windows مع المعاينة المرندرة.
- **معايرة الـvisemes**: قنوات visemes الـ15 مبنية على وصفات ARKit الابتدائية المعلنة provisional في سكريبت التحويل؛ تحتاج معايرة صوتية عربية فونيمية (المرحلة 5).
- **أداء Windows**: قياس RAM/FPS مع الرسوميات المدمجة قبل أي استبدال للموديل الافتراضي.
- الموديل الافتراضي `assets/LUNA.glb` لم يُستبدل — المرشح ملف منفصل (`LUNA-Attractor.glb`) يُنتج بـ`tools/run-attractor-conversion.ps1` على جهاز المالك.

## 14. إعادة تنفيذ مستقلة على Blender 5.0.1 (13 ديسمبر 2026) — عيبان مكتشفان ومصلحان

أُعيد تنفيذ خط الأنابيب كاملًا (فحص → معاينة → تحويل → تكميم → مدقق صارم) على **bpy 5.0.1** بدل 4.5.17، مع تحقق ببصمات Git blob للمصدرين. النتيجة: `valid: true`، 52/52 ARKit، 15/15 visemes، GLB نهائي 9.90 MiB — مطابق لتقرير 12 ديسمبر. لكن إعادة التنفيذ كشفت عيبين لم يكشفهما الفحص الهيكلي:

1. **اتجاه الشخصية (حرج):** مستورد FBX الجديد في Blender 5.0 لم يعد يدير هياكل Y-up إلى عالم Z-up (Blender 4.5 كان يفعل)، فيخرج المرشح **مستلقيًا على ظهره** — الرأس عند +Y والقدمان عند الصفر — والمدقق الهيكلي لا يفحص الاتجاه فمرّ بصمت. الإصلاح: `_ensure_upright` في سكربت التحويل يكتشف الوضعية من مواضع عظام Head/Foot ويدير الجذور +90°X عند الحاجة، مع حماية مطابقة في سكربت المعاينة. بعد الإصلاح: Head Z=171 > Hips Z=116 > Foot Z=17.
2. **رندر أسود في سكربت المعاينة:** الأصول الخام بمقياس سنتيمتري (100×) تجعل الكاميرا الافتراضية (`clip_end` = 100 وحدة) تقصّ الموديل الواقع على ~206 وحدات، والإضاءة الثابتة (1150W) لا تكفي للمقياس — فتخرج المعاينة سوداء حتى على Windows بكرت رسوميات. الإصلاح: تطبيع الاستيراد إلى قطر 1.7 وحدة (مقياس متري) قبل تأطير الكاميرا والإضاءة.

**دليل تشوه قنوات ARKit المرندرة** (على GLB المرشح النهائي، Cycles/CPU):
- ابتسامة (`mouthSmileLeft/Right=1.0, jawOpen=0.35, browInnerUp=0.4`): **985 بكسل** يتغيرون عن الوضع المحايد — `docs/reports/assets/LUNA_ATTRACTOR_EXPRESSION_SMILE.png`
- رمشة (`eyeBlinkLeft/Right=1.0, mouthFunnel=0.5`): **208 بكسل** — `LUNA_ATTRACTOR_EXPRESSION_BLINK.png` مقابل `LUNA_ATTRACTOR_EXPRESSION_NEUTRAL.png`

يبقى القرار البصري للهوية واعتماد الشكل لجلسة `docs/plans/LUNA_CHARACTER_DECISION_SESSION_AR.md` على جهاز المالك.
