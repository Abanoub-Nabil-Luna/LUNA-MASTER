# NVIDIA Nemotron 3 Ultra — مرجع مختار لـVEIO

**المصدر:** https://github.com/NVIDIA-NeMo/Nemotron  
**الالتزام المثبّت:** `bd3d02a948eb41970330c32539dc5d95f50ea642`  
**التاريخ:** 6 ديسمبر 2026  
**ترخيص ملفات المستودع:** Apache-2.0 (النص الأصلي محفوظ في `THIRD_PARTY_LICENSE.txt`).

## لماذا أضفناه؟

Nemotron 3 Ultra نموذج أساس قوي للاستدلال والمهام الوكيلة طويلة السياق، وليس إطار مساعد مكتبي. أفضل استفادة مباشرة لـVEIO هي إضافته كمزوّد نموذج اختياري من NVIDIA NIM، والاستفادة من دليل NVIDIA لربطه بوكلاء البرمجة مثل OpenHands وHermes وOpenCode.

## الأصول الأصلية التي احتفظنا بها

- `upstream/Nemotron-3-Ultra-README.md`: دليل NVIDIA الرسمي لخيارات vLLM وSGLang وTensorRT-LLM وموارد الاستخدام.
- `upstream/OpenScaffoldingResources-README.md`: إعدادات Hosted NIM وOpenRouter وربط النموذج بأدوات OpenHands CLI وHermes Agent وغيرها.
- `upstream/vllm_cookbook.ipynb`: مثال تشغيل النموذج عبر واجهة OpenAI-compatible، بما فيها المحادثة المتدفقة، tool calling، والتحكم في reasoning.
- `THIRD_PARTY_LICENSE.txt`: ترخيص كود ووثائق مستودع NVIDIA الأصلي.

## إعداد VEIO

أُضيف NVIDIA NIM إلى `modules/core/lok_model_router.py` عبر الموجّه الموجود، دون إنشاء Router ثانٍ أو تغيير المزوّد الافتراضي.

الإعدادات الاختيارية في `.env`:

```dotenv
LOKY_PROVIDER=nvidia
NVIDIA_API_KEY=ضع_المفتاح_محليًا_هنا
LOKY_NVIDIA_MODEL=nvidia/nemotron-3-ultra-550b-a55b
LOKY_NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
LOKY_NVIDIA_TOP_P=0.95
LOKY_NVIDIA_MAX_OUTPUT_TOKENS=32768
LOKY_NVIDIA_ENABLE_THINKING=on
LOKY_PROVIDER_FALLBACKS=ollama,gemini,groq
```

لا تضع المفتاح داخل Git أو المحادثات. اترك `LOKY_PROVIDER` على قيمته الحالية ما لم ترغب في اختيار NVIDIA بنفسك. المفتاح المطلوب هو مفتاح NVIDIA API/NIM، وليس مفتاح OpenAI أو Groq.

## الحدود والمتطلبات

- نسخة API المستضافة لا تحتاج تنزيل أوزان ولا تثبيت vLLM داخل VEIO؛ لكنها ترسل نص الطلب إلى مزوّد الخدمة السحابي وتحتاج اتصالًا ومفتاح NVIDIA صالحًا.
- معرّف النموذج المستضاف: `nvidia/nemotron-3-ultra-550b-a55b`.
- النموذج يحتوي 550B معامل إجمالي و55B نشطًا لكل token، وبنافذة سياق معلنة تصل إلى 1M token. دليل إعداد الوكلاء يذكر سقف خرج يصل إلى 32,768 token.
- تشغيل الأوزان محليًا ليس مناسبًا لجهاز Windows مكتبي عادي: بطاقة NVFP4 الرسمية تذكر حدًا أدنى يتضمن 4 وحدات GB200/B200/GB300/B300 أو 8 وحدات H100. نسخة BF16 تحتاج عتادًا أكبر.
- قائمة اللغات المنشورة في بطاقة النموذج لا تذكر العربية. لذلك لا نعتمد عليه وحده للصوت العربي أو المحادثة المصرية قبل اختبار الجودة؛ الأفضل تجربته لمهام الاستدلال والبرمجة والبحث بالإنجليزية أولًا.
- ترخيص كود المستودع Apache-2.0 لا يمنح تلقائيًا ترخيص أوزان النموذج؛ بطاقة الأوزان تذكر OpenMDW License Agreement 1.1. لم ننقل الأوزان أو أي ملفات ضخمة أو بيانات تدريب.

## حالة الدمج

- تمت إضافة مزوّد `nvidia` واسم بديل `nemotron` إلى ModelRouter الحالي.
- تمت إضافة نموذج Nemotron الافتراضي وعنوان NVIDIA NIM ورأس Bearer Authorization.
- تمت إضافة سقف آمن لخرج NVIDIA لا يتجاوز 32K، و`top_p=0.95`، مع خيار تعطيل reasoning صراحةً.
- بقي المفتاح واختبار اتصال حيّ على حساب NVIDIA مسؤولية إعدادك المحلي؛ لم نستخدم مفتاحًا حقيقيًا أو ندّعِ نجاح اتصال غير مجرّب.
- الملفات هنا مراجع من المصدر الرسمي؛ لم ننسخ نموذج الأوزان ولم نضف اعتماديات ثقيلة.

## المصدر

- NVIDIA Nemotron repository: https://github.com/NVIDIA-NeMo/Nemotron
- Model page: https://research.nvidia.com/labs/nemotron/Nemotron-3-Ultra/
- NVIDIA NIM model card: https://build.nvidia.com/nvidia/nemotron-3-ultra-550b-a55b/modelcard
- Hugging Face model card: https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-BF16
