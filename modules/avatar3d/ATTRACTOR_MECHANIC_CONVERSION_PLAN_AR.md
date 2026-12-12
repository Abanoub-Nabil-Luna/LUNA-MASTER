# خطة فحص وتحويل Attractor Mechanic إلى موديل LUNA

الحالة: **مرشح أول — تم استرجاع محتوى الأصل من GitHub API والتحقق من بصمتي Git blob؛ لم تُ materialize الملفات في بيئة Blender بعد، ولم يُنفذ preflight أو تحويل أو اعتماد.**

## 1. المصدر والترخيص

- المشروع: https://github.com/s0ck3t/VideoIntoBlenderModel
- ملف FBX: `assets/rigs/attractor_mechanic_tpose.fbx`
- الخامة المصاحبة: `assets/rigs/attractor_mechanic_tpose.png`
- سجل الترخيص: `assets/licences.json` و `assets/LICENCES.md`
- سجل المصدر يعلن الملف CC0-1.0، ويسمح بالاستخدام التجاري ولا يشترط نسبة العمل لصاحبه.
- بيانات المصدر المعلنة: 61 عظمة، 52 ARKit shape keys، 28,607 vertices، 63,995 polygons، وخامة diffuse بحجم 4096×4096.

ترخيص كود مشروع المصدر Apache-2.0 لا يحل محل سجل ترخيص الموديل نفسه؛ نعتمد على سجل الأصل المحدد للـFBX والخامة.



## 1.1 استرجاع الأصل والتحقق من المصدر (2026-12-11)

تمكننا من استرجاع محتوى الملفين عبر GitHub Contents API بصيغة Base64، لذلك لم يعد المصدر مجرد رابط غير قابل للوصول:

| الأصل | Git blob SHA | حجم المحتوى التقريبي |
|---|---|---:|
| `attractor_mechanic_tpose.fbx` | `611c60c0fca0fcc0b4dae0b7a12cc6fdce85602e` | 22.05 MB |
| `attractor_mechanic_tpose.png` | `76fd605c8f0b157b70389f1ba53b3837b195a231` | 17.55 MB |

هذه بصمات Git blob وليست SHA-256 للملفات. أحجام MB أعلاه محسوبة من أطوال Base64 المسترجعة، وليست قياسًا عبر نظام الملفات. لا تزال الملفات بحاجة إلى تنزيل/استخراج فعلي في بيئة العمل ثم حساب SHA-256 وتشغيل Blender preflight؛ لا ندّعي أن فحص FBX قد نُفّذ. ملف PNG المصاحب كبير نسبيًا، وملف FBX أكبر من حد GLB النهائي، لكن حد 10 MiB ينطبق على GLB الناتج لا على ملف المصدر. يجب اختبار ضغط/تصغير الخامة على نسخة عمل مع الحفاظ على morphs.

## 2. عقد VEIO الذي يجب أن ينجح

المدقق الفعلي هو `src/luna-glb-contract.js`. النجاح يتطلب كل ما يلي في ملف GLB واحد:

- GLB 2.0 ذاتي الاحتواء، من دون صور أو buffers خارجية.
- الحجم النهائي لا يتجاوز 10 MiB لميزانية عارض VEIO الحالية.
- وجود 52 قناة ARKit بالأسماء القياسية المحددة في العقد.
- وجود 15 قناة Oculus: `viseme_sil`, `viseme_PP`, `viseme_FF`, `viseme_TH`, `viseme_DD`, `viseme_kk`, `viseme_CH`, `viseme_SS`, `viseme_nn`, `viseme_RR`, `viseme_aa`, `viseme_E`, `viseme_I`, `viseme_O`, `viseme_U`.
- كل قناة وجه مطلوبة يجب أن تحرك مواضع vertices فعلًا؛ وجود اسم shape key أو قناة فارغة لا يكفي. الاستثناء الوحيد هو `viseme_sil` التي يجوز أن تكون محايدة.
- كل تعبيرات الوجه المطلوبة يجب أن تكون على primitive وجه واحد، مربوط بجلد/skin واحد يحتوي عظام TalkingHead الـ24 المطلوبة.
- يجب أن تكون عقدة `Armature` جذرًا في المشهد النشط، مع وجود عظام التنفس المطلوبة.

ملاحظة مهمة: بيانات المصدر تعلن 52 ARKit، لكنها لا تثبت وجود 15 Oculus visemes ولا تطابق أسماء عظام TalkingHead أو عقدة Armature المطلوبة. لا نعتبر هذه المتطلبات متحققة قبل الفحص.

## 3. مسار الفحص غير المدمر

المستودع يحتوي بالفعل على فاحص FBX للـMetaPerson/AvatarSDK، لكنه في الواقع يفحص ملفات FBX عامة ويستطيع تقييم:
- كل mesh منفصلًا، فلا يجمع shape keys من meshes مختلفة.
- أسماء ARKit وOculus aliases.
- وجود تشوه هندسي غير صفري لكل morph مطلوب.
- ارتباط mesh بواحد من armatures المكتملة.
- أسماء العظام المطلوبة، الخامات المفقودة، وحجم الملف وSHA-256.

يمكن تشغيله على ملف Attractor أيضًا، رغم الاسم التاريخي للسكريبت:

```powershell
.\tools\run-metaperson-preflight.ps1 -FbxPath "C:\Models\attractor_mechanic_tpose.fbx"
```

أو مباشرة:

```powershell
blender --background --python modules/avatar3d/tools/blender/inspect-metaperson-fbx.py -- --input "C:\Models\attractor_mechanic_tpose.fbx" --output "C:\Models\attractor-mechanic-veio-preflight.json"
```

هذا فحص فقط: لا يعيد تسمية العظام، ولا ينشئ visemes، ولا يصدّر GLB، ولا يغيّر ملف FBX الأصلي. يجب الاحتفاظ ببصمة SHA-256 قبل وبعد الفحص.

## 4. ما لا يجب فعله

- لا تستخدم `convert-rocketbox.py` مباشرة على هذا الملف؛ هذا المحول مكتوب لأسماء Biped الخاصة بـRocketbox ولخامات ذلك المصدر، وليس محولًا عامًا.
- لا تفترض أن 61 عظمة تعني تلقائيًا تطابق أسماء TalkingHead.
- لا تعتبر 52 ARKit دليلًا على وجود 15 Oculus visemes.
- لا تنشئ قنوات viseme فارغة لمجرد جعل المدقق يمر.
- لا تعمل decimation أو تطبيق modifiers أو حذف shape keys على الملف الأصلي.
- لا تستبدل `assets/LUNA.glb` الحالي قبل اكتمال الفحص والتحويل والقبول.

## 5. خطة التحويل بعد نجاح الفحص

1. إنشاء نسخة عمل Blender منفصلة مع حفظ FBX الأصلي دون تغيير.
2. مطابقة العظام وإعادة تسميتها إلى عقد TalkingHead، مع الحفاظ على hierarchy وskin weights وeye joints.
3. الحفاظ على الـ52 ARKit الأصلية وعدم استبدالها بتعبيرات مصطنعة.
4. إنشاء 15 Oculus visemes على نسخة العمل فقط. يمكن استخدام `build-visemes-from-arkit.py` كنقطة بداية تجريبية، لكنه لا يعد معايرة نهائية؛ يجب فحص كل شكل فم بصريًا وتعديل أوزانه، ثم التأكد أن كل morph يحرك vertices فعلًا.
5. تصغير الخامة من 4K إلى 1K أولًا، مع مقارنة الجودة. لا نعتمد 2K إلا إذا ثبتت حاجة بصرية.
6. تقليل mesh فقط عند الضرورة وبعد التأكد من بقاء جميع الـ52 تعبيرًا سليمة.
7. تصدير GLB ذاتي الاحتواء ثم تشغيل:

```powershell
cd modules/avatar3d
npm run validate:final -- "C:\Models\LUNA-Attractor.glb"
```

8. تشغيل نموذج GLB في TalkingHead/VEIO، ثم فحص تعبيرات الوجه والرمش والنظر والشفاه بالعربية المصرية، ثم اختبار الحجم والأداء على Windows مع جهاز VEIO المستهدف.

## 6. شروط قبول الموديل كـLUNA

لن يصبح الموديل الافتراضي إلا بعد:
- نجاح المدقق الصارم دون استثناءات.
- فحص بصري لكل ARKit وOculus channel.
- نجاح skeleton/skin والرمش والنظر والتنفس والـidle.
- معايرة visemes على كلام عربي فعلي، وليس مجرد اختبار أسماء القنوات.
- اجتياز حد 10 MiB، ثم اختبار الذاكرة والإطارات على الجهاز المستهدف.
- تسجيل SHA-256 للمصدر والنسخة المحوّلة، وإرفاق ترخيص CC0 ومصدر الخامة.
- وجود fallback إلى موديل LUNA الحالي حتى اكتمال اختبار Windows.

**القرار الحالي:** الاستمرار في فحص Attractor Mechanic هو أفضل خطوة تالية، لكن لا توجد حتى الآن أدلة كافية لاعتماده أو الادعاء بأنه أصبح موديل LUNA.

## 7. بوابة فحص Blender المؤتمتة (2026-12-12)

أضيف مسار فحص منفصل في المستودع لتشغيل الاستقبال الأولي على GitHub Runner دون تنزيل FBX/PNG على جهاز التطوير:

- Workflow: `.github/workflows/avatar-attractor-preflight.yml`.
- أداة المعاينة غير المدمرة: `tools/blender/render-fbx-preview.py`؛ تستورد المصدر في مشهد مؤقت وتُنتج صورة معاينة فقط، ولا تحفظ تغييرات في FBX.
- يثبت الـWorkflow مصدر VideoIntoBlenderModel عند commit `c1f1fa8f01524d60197c4d65306349e266d339cb` ويتحقق من الحجم وGit blob SHA-1 لكل من FBX وPNG قبل الاستيراد.
- يحفظ تقرير `inspect-metaperson-fbx.py` وصورة المعاينة كـArtifact باسم `LUNA-Attractor-preflight` عند نجاح Runner.

**نتيجة التشغيل الحالية:** التشغيل `48907576661` للموديل فشل، ثم فشل إعادة التشغيل الثانية أيضًا. لم تُرجع GitHub أي Steps أو Logs للـJob، ولم يظهر أي Artifact. وفي نفس الوقت فشل تشغيل Windows رقم `48907576670` قبل توفير سجلات الخطوات أيضًا. لذلك هذه النتيجة لا تثبت فشل FBX أو نجاحه؛ إنها تعني أن بيئة GitHub Actions لم تعطنا نتيجة Blender قابلة للفحص.

**حالة الاستبدال:** لم يتم إنشاء GLB بديل، ولم يتم استبدال `assets/LUNA.glb` أو مسار التحضير الافتراضي. يظل Rocketbox الحالي هو الـFallback التقني. لا يُسمح بتغيير الافتراضي قبل ظهور تقرير FBX، ونجاح عقد GLB، ومراجعة صورة الموديل، ومعايرة visemes، واختبار Windows الفعلي.

## 8. فحص بنية FBX مباشرةً وتحديث عقد التحويل (2026-12-12)

تم تحليل بنية FBX الثنائية المقفولة على commit المصدر `c1f1fa8f01524d60197c4d65306349e266d339cb` عبر GitHub Contents API، من دون تعديل الملف الأصلي:

- إصدار الملف FBX 7.4، والحجم 21,690,956 بايت، وتطابق Git blob مع `611c60c0fca0fcc0b4dae0b7a12cc6fdce85602e`.
- يحتوي على Geometry أساسي واحد باسم `attractor_mechanic_tpose_Surface`، وقراءة مصفوفة Vertices تعطي 28,607 رأسًا.
- يوجد 52 `BlendShapeChannel` و52 Shape Geometry منفصلة، وكل قناة مرتبطة بــBlendShape الخاص بالـMesh الأساسي.
- الأسماء الـ52 تطابق قائمة ARKit التي يطلبها VEIO، بما فيها قنوات `eyeLook*` الثمانية.
- يحتوي على 52 عقدة من نوع LimbNode بأسماء `rig:Hips`, `rig:Spine`, ...، مع عقدة جذر اسمها `Armature`. فهرس الأصل يعلن 61 عظمة؛ التحليل البنيوي المباشر أحصى 52 LimbNode فقط، ولذلك يجب عدم اعتماد رقم 61 قبل تفسير الفرق.
- لا توجد عقدتا `LeftEye` و`RightEye` في مجموعة العظام المستخرجة. بديل تحكم العين موجود بالفعل في قنوات ARKit الثمانية، ومحرك VEIO يرسل هذه القنوات عبر `behavior-bridge.js`. لذلك حدّثنا عقد GLB ليسمح بزوج عظام عين حقيقي أو بهذه القنوات الثماني إذا كانت تشوّه vertices فعلًا.
- قناة الصمت `viseme_sil` مسموح لها وحدها أن تكون صفرية؛ لا يتم قبول أي قناة وجه أخرى بلا تشوه.

هذه النتائج تثبت أسماء وبنية FBX وقنواته، لكنها لا تستبدل فحص Blender لروابط skin weights أو مراجعة صورة كل تعبير.

## 9. ملفات التحويل الجديدة

أضيفت الأدوات التالية إلى المستودع:

- `tools/blender/convert-attractor-to-luna.py`: يستورد FBX في مشهد Blender جديد، يطبّع أسماء العظام `rig:` ويحافظ على أسماء مجموعات vertex groups المقابلة، يتحقق من وجود ARKit الأصلي، ينشئ Visemes مشتقة من ARKit، يصغّر الصور إلى 1K ويضمّنها، ثم يصدر GLB مرشحًا. لا يكتب على FBX الأصلي ولا على `assets/LUNA.glb`.
- `scripts/sparsify-morph-targets.mjs`: يحوّل POSITION morph targets الكثيفة إلى glTF sparse accessors، ويحذف bufferViews الكثيفة التي لم تعد مستخدمة بدل الاحتفاظ بها داخل BIN. يرفض أي قناة وجه مطلوبة بلا حركة حقيقية، ويعيد تشغيل مدقق عقد VEIO وحد 10 MiB.
- `tests/test_attractor_conversion_recipe.py` واختبارات إضافية في `src/luna-glb-contract.test.js`: تغطي تطبيع العظام، مصادر Visemes، دعم eye-look fallback، ضغط morphs، ورفض القنوات الفارغة.

**وصف مهم للـVisemes:** القنوات الـ14 المولّدة هي وضعيات مشتقة من مزج قنوات ARKit، وليست Visemes أصلية من FBX. لا نصفها بأنها معايرة أو نهائية قبل معاينتها على وجه الشخصية ومزامنتها مع كلام عربي فعلي. قناة `viseme_sil` محايدة عمدًا.

## 10. مسار بناء GLB المرشح

Workflow `.github/workflows/avatar-attractor-preflight.yml` أصبح ينفذ المراحل التالية عند توفر Runner:
1. تنزيل FBX والخامة من commit المصدر المثبّت والتحقق من الحجم وGit blob SHA قبل فتحهما.
2. تشغيل preflight غير مدمر ورندر معاينة المصدر.
3. تنفيذ تحويل Blender إلى `LUNA-Attractor-raw.glb`.
4. تشغيل sparse optimizer لإزالة مصفوفات morph الكثيفة غير المستخدمة.
5. تشغيل `validate-luna-final-model.mjs` على GLB الناتج ورفض أي ملف أكبر من 10 MiB.
6. رفع ملفات الفحص والصورة والـGLB والتقارير كـArtifact فقط.

**ملاحظة تنفيذية:** حتى آخر مراجعة لم تنفذ GitHub Actions أي خطوة فعلية؛ الـJobs كانت تفشل قبل تخصيص Runner (`runner_id=0`, دون خطوات أو Logs). لذلك لم يُنتج هذا المسار GLB فعليًا بعد. الأدوات أصبحت في المستودع، لكن لا نعتبر التحويل مكتملًا قبل نجاح تشغيل Blender والـvalidator وفتح الناتج بصريًا.

## 11. الوضع النهائي لهذه المرحلة

- فحص أسماء وقنوات FBX: مكتمل على مستوى البنية الثنائية.
- التحويل الآلي: كوده موجود، ولم يُنفذ بعد في Blender.
- إنشاء Visemes مشتقة: موجود في محوّل Blender، وغير معايرة بصريًا أو صوتيًا.
- ضغط glTF sparse: كوده واختباراته أضيفت، ولم يُختبر على GLB حقيقي من Blender.
- GLB تحت 10 MiB: غير مثبت بعد.
- استبدال الموديل الافتراضي: لم يحدث؛ يظل Rocketbox محفوظًا كـFallback.
- اعتماد LUNA بصريًا: غير مكتمل؛ صورة المصدر المنشورة تصور شخصية ميكانيكية stylized بملابس عمل، ويجب تقييمها مقابل مواصفات المظهر النهائية لـLUNA قبل اعتمادها.

## 12. آخر محاولة تنفيذ بعد اكتمال خط التحويل (2026-12-12)

تم تشغيل Workflow التحويل بعد إضافة محوّل Blender، وضغط sparse، واختبارات عقد GLB، وربطها بــmain. آخر تشغيل هو:
- Run: `48910002115`
- Commit: `5663e9ab47c90fe9b270439e687eb701009dcf80`
- النتيجة: `failure` قبل أي خطوة تنفيذ؛ قائمة Steps فارغة، وسجل المهمة غير متاح (`BlobNotFound`)، ولم يتم إنشاء Artifact.

أُعيدت محاولة سابقة كذلك ولم تتغير النتيجة. لذلك يبقى الاستنتاج الدقيق: **مسار التحويل والكود والاختبارات مضافة إلى main، لكن Blender لم ينفذ التحويل على FBX، ولم ينتج GLB فعلي أو تقرير validator.** لا تستبدل النموذج الافتراضي حتى يتوفر Runner أو بيئة Blender فعلية وتنجح جميع بوابات القبول.

## 13. تشغيل محلي بديل على Windows

لأن GitHub Actions ما زال يفشل قبل تخصيص Runner، أضيف سكربت PowerShell موحدًا:
`tools/run-attractor-conversion.ps1`

التشغيل من مجلد المستودع بعد توفر Blender 4.5+ وNode.js 22+:

```powershell
.\tools\run-attractor-conversion.ps1
```

أو تحديد ملف Blender صراحةً:

```powershell
.\tools\run-attractor-conversion.ps1 -BlenderPath "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"
```

يقوم السكربت بتنزيل FBX والخامة فقط إلى `build/attractor-local/source` إن لم تكونا موجودتين، ويطابق الحجم وGit blob قبل تشغيل Blender. ثم ينفذ الفحص، والمعاينة، والتحويل، وضغط morphs، ومدقق GLB النهائي. لا يثبت Blender تلقائيًا، ولا يستبدل `assets/LUNA.glb`. الناتج المرشح يكون في `build/attractor-local/LUNA-Attractor.glb`.

هذا المسار بديل قابل للتشغيل عند توفر Blender محليًا؛ لم يتم تشغيله داخل هذه الجلسة بعد.
