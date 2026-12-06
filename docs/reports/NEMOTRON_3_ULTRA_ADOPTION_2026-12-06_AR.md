# إضافة NVIDIA Nemotron 3 Ultra إلى VEIO — تقرير 6 ديسمبر 2026

## ملخص التنفيذ

تمت إضافة NVIDIA Nemotron 3 Ultra كمزوّد نماذج اختياري في **ModelRouter الحالي**، مع حفظ مجموعة صغيرة من أدلة NVIDIA الرسمية داخل مستودع LUNA-MASTER. لم ننشئ موجّهًا ثانيًا، ولم نغيّر اختيار Gemini الافتراضي، ولم ننسخ أوزان النموذج أو نضيف اعتماديات ثقيلة.

- المستودع الخارجي: https://github.com/NVIDIA-NeMo/Nemotron
- الالتزام المثبّت لمصادر Nemotron: `bd3d02a948eb41970330c32539dc5d95f50ea642`
- الملفات المرجعية المضافة: 6 ملفات تحت `docs/research/imported/nemotron-3-ultra/`
- كود الربط المعدّل: `modules/core/lok_model_router.py`
- الإعدادات الموثقة: `.env.example`
- الاختبارات المضافة: `tests/test_model_router.py`

## أفضل أجزاء GitHub التي أخذناها

### 1. OpenScaffoldingResources — الأكثر مباشرة لـVEIO

المسار الأصلي:
`usage-cookbook/Nemotron-3-Ultra/OpenScaffoldingResources/README.md`

أهم ما فيه إعدادات NVIDIA NIM وOpenRouter وربط Nemotron بأدوات وكلاء مثل OpenHands CLI وHermes Agent وOpenCode وKilo. اخترناه لأنه يقدم طريقة توصيل النموذج إلى Agent Harnesses بدل البدء من الصفر في تكوين الموفر.

### 2. vLLM Cookbook — الأفضل للتشغيل المستضاف ذاتيًا

المسار الأصلي:
`usage-cookbook/Nemotron-3-Ultra/vllm_cookbook.ipynb`

يحتوي أمثلة لواجهة OpenAI-compatible، والمحادثة المتدفقة، وtool calling، وتبديل reasoning. احتفظنا به مرجعًا إذا قررنا لاحقًا تشغيل النموذج على خادم GPU خاص.

### 3. Nemotron 3 Ultra Usage README

المسار الأصلي:
`usage-cookbook/Nemotron-3-Ultra/README.md`

يجمع بدائل النشر vLLM وSGLang وTensorRT-LLM، مع روابط fine-tuning وRL. لم ننقل وصفات التدريب الضخمة لأنها ليست جزءًا من تطبيق سطح المكتب.

## ما تغير في VEIO

- إضافة أسماء المزوّد `nvidia` والاسم المستعار `nemotron` و`nvidia-nim`.
- المعرف الافتراضي: `nvidia/nemotron-3-ultra-550b-a55b`.
- نقطة النهاية الافتراضية: `https://integrate.api.nvidia.com/v1`.
- المفتاح يُقرأ من `NVIDIA_API_KEY` فقط، ولا يُكتب في ملفات المشروع أو السجلات.
- استخدام Bearer Authorization وواجهة `/chat/completions` المتوافقة مع OpenAI.
- تعيين `top_p=0.95` افتراضيًا لهذا المزوّد، وحد خرج لا يتجاوز 32,768 token.
- reasoning يعمل افتراضيًا بحسب إعداد النموذج؛ يمكن تعطيله عبر `LOKY_NVIDIA_ENABLE_THINKING=off`.
- لا يحدث fallback إلى أي مزوّد آخر إلا إذا حُدد صراحةً في `LOKY_PROVIDER_FALLBACKS`.
- وضع الخصوصية المحلي يستبعد NVIDIA مثل أي مزوّد سحابي.

## إعداد التشغيل

أضف المفتاح محليًا في ملف `.env` الخاص بك:

```dotenv
LOKY_PROVIDER=nvidia
NVIDIA_API_KEY=your_nvapi_key
LOKY_NVIDIA_MODEL=nvidia/nemotron-3-ultra-550b-a55b
LOKY_NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
LOKY_NVIDIA_TOP_P=0.95
LOKY_NVIDIA_MAX_OUTPUT_TOKENS=32768
LOKY_NVIDIA_ENABLE_THINKING=on
LOKY_PROVIDER_FALLBACKS=ollama,gemini,groq
```

**لا ترسل المفتاح في المحادثة ولا تحفظه في GitHub.** احصل عليه من NVIDIA API Catalog / build.nvidia.com. يحتاج VEIO اتصال إنترنت ومفتاحًا صالحًا. لم نختبر مفتاحًا حيًا لأن المستخدم لم يضع مفتاحًا داخل بيئة المستودع.

## هل يمكن تشغيل الأوزان على جهازك؟

هذا غير عملي على جهاز Windows مكتبي اعتيادي. بطاقة النموذج تذكر 550B معامل إجمالي و55B معامل نشط لكل token وسياقًا يصل إلى 1M token. الحد الأدنى المنشور لنسخة NVFP4 يتضمن 4 وحدات GB200/B200/GB300/B300 أو 8 وحدات H100. نسخة BF16 تحتاج عتادًا أكبر. لذلك اخترنا NIM المستضاف الآن، ويمكن استخدام vLLM/SGLang/TensorRT-LLM على خادم مركز بيانات لاحقًا.

## اللغة والاستخدام المقترح

بطاقة النموذج المنشورة تذكر الإنجليزية والفرنسية والإسبانية والإيطالية والألمانية واليابانية والكورية والهندية والبرتغالية البرازيلية والصينية؛ **العربية ليست ضمن قائمة اللغات المذكورة**. لهذا نوصي بتجربته أولًا في البرمجة والاستدلال والبحث التقني باللغة الإنجليزية، وعدم اعتباره بديلًا مضمون الجودة للمحادثة المصرية أو الصوت العربي قبل إجراء تقييم فعلي.

## الترخيص

- ملفات المصدر والوثائق المأخوذة من مستودع NVIDIA محفوظة مع Apache-2.0 في `THIRD_PARTY_LICENSE.txt`.
- أوزان Nemotron لها اتفاقية منفصلة OpenMDW License Agreement 1.1 وفق بطاقة النموذج. لم ننسخ الأوزان، ولا يعتبر ترخيص كود المستودع ترخيصًا لها.

## حالة التحقق والمهام المتبقية

أُضيفت اختبارات تغطي alias/defaults، عنوان API والـheaders، حد الخرج وtop-p، إيقاف reasoning، redaction، والفشل بالمصادقة مع fallback صريح. **إضافة الاختبارات لا تعني أنها نجحت بعد**؛ نحتاج نتيجة GitHub Actions على آخر commit.

المطلوب منك عند التجربة:
1. إنشاء مفتاح NVIDIA NIM محليًا ووضعه في `.env`.
2. اختيار `LOKY_PROVIDER=nvidia` أو تجربة `nemotron` كاسم مزود.
3. التأكد من أن اشتراك/صلاحية المفتاح تشمل النموذج المحدد؛ HTTP 401/403 يعني مشكلة اعتماد/وصول، وليس ضرورة تغيير model ID.
4. تجربة طلب برمجي طويل بالعربية والإنجليزية وطلب يستخدم أدوات VEIO؛ النموذج قد يرد بنص نهائي، لكن مسار native tool-calls من NVIDIA لم يُبنَ هنا كطبقة منفصلة.

لم يتم تعديل واجهة المزوّدين الرسومية أو اعتماد Nemotron كمزود افتراضي. الربط الحالي اختياري من خلال إعدادات البيئة فقط.
