# خطة فحص وتحويل Attractor Mechanic إلى موديل LUNA

الحالة: **مرشح أول للاختبار فقط — لم يتم تنزيله أو تحويله أو اعتماده بعد.**

## 1. المصدر والترخيص

- المشروع: https://github.com/s0ck3t/VideoIntoBlenderModel
- ملف FBX: `assets/rigs/attractor_mechanic_tpose.fbx`
- الخامة المصاحبة: `assets/rigs/attractor_mechanic_tpose.png`
- سجل الترخيص: `assets/licences.json` و `assets/LICENCES.md`
- سجل المصدر يعلن الملف CC0-1.0، ويسمح بالاستخدام التجاري ولا يشترط نسبة العمل لصاحبه.
- بيانات المصدر المعلنة: 61 عظمة، 52 ARKit shape keys، 28,607 vertices، 63,995 polygons، وخامة diffuse بحجم 4096×4096.

ترخيص كود مشروع المصدر Apache-2.0 لا يحل محل سجل ترخيص الموديل نفسه؛ نعتمد على سجل الأصل المحدد للـFBX والخامة.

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
