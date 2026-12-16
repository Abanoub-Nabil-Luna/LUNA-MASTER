# إكمال تكامل DeepSeek داخل VEIO — 15 ديسمبر 2026

## ما تم ربطه

- إعلان دعم إدخال الصور عبر DeepSeek Flash، بعد تحويل حمولة VEIO الداخلية `images` إلى OpenAI-compatible `image_url` blocks.
- دعم function/tool calls الأصلي في DeepSeek Chat Completions، مع تمرير مخططات الأدوات المتاحة في نطاق ToolAgent الحالي فقط.
- تحويل استدعاءات DeepSeek الأصلية إلى مغلف داخلي؛ التنفيذ يظل داخل `ToolAgent` و`ToolRegistry`، بما فيه التحقق من JSON Schema، الموافقات، فحص الأسرار، وLuna Gate.
- دعم دفعات الاستدعاءات المتعددة، مع سقف لكل دورة، ووقف الدفعة فور رفض/فشل أداة؛ لا تنفذ الأداة النموذجية بنفسها أي شيء.
- استخدام وضع DeepSeek غير التفكيري عند طلب الأدوات حتى تبقى صيغة Chat Completions متوافقة مع tool_choice.
- رفض الصور عند اختيار نموذج DeepSeek غير Flash، بدل إرسال حمولة لنموذج غير موثق أنه يدعم الرؤية.
- إضافة اختبارات offline لطلب الأدوات، تحويل الصور، فشل JSON، وحدود التنفيذ في الوكيل.

## ما لم أدّعِ اكتماله

- تم تنفيذ Streaming/SSE للنص الظاهر في محادثات VEIO العادية عبر DeepSeek Chat Completions. سجل القدرات يعلن `streaming=true` الآن؛ لا يُنفذ `tool_calls` أثناء stream العادي، وتظل استدعاءات الأدوات ضمن مسار ToolAgent غير المتدفق والمُتحقق منه.
- تم توصيل JSON-object mode عبر `response_format={"type":"json_object"}` في Chat Completions، مع طلب كلمة `JSON` في رسائل النظام/المستخدم قبل الاتصال، والتحقق محليًا من صلاحية JSON وكونه كائنًا أعلى المستوى. لا يزال JSON Schema الصارم وDeepSeek Responses API غير موصولين؛ لذلك القدرة المسجلة تعني JSON-object mode فقط ولا تدّعي مطابقة Schema. ويرفض المسار أيضًا الرد الفارغ، ومخرجات JSON غير الكائنية، ومحاولات إرجاع tool_calls بدل كائن JSON.
مثال استخدام من الكود:
```python
from modules.core.providers.lok_model_router import ModelRouter

router = ModelRouter.from_env()
reply = router.complete(
    [{"role": "user", "content": "Return JSON with answer and count."}],
    response_format={"type": "json_object"},
)
```

يجب أن يحتوي نص system أو user على كلمة `JSON`؛ ويعيد الراوتر كائن JSON صالحًا فقط، وإلا يرفع `ModelRouterError`. وضع JSON-object منفصل عن native tool calls في الطلب نفسه.

- لم يُجر اختبار اتصال حي باستخدام مفتاح DeepSeek حقيقي.
- مسار الصور الموثق هنا خاص بـ`deepseek-flash`; لا يُفعّل تلقائيًا لنموذج Pro.
- لا يمنح native tool calling أي صلاحية جديدة: الأداة لا تُنفذ إلا بعد فحص المخطط والبوابات الحالية.

## الاختبارات المقترحة للتشغيل

```bash
pytest tests/test_model_router.py tests/test_tool_agent_permission_gate.py tests/test_veio_tool_registry.py
ruff check modules/core/providers/lok_model_router.py modules/core/providers/provider_registry.py modules/core/agents/loky_agent_loop.py tests/test_model_router.py tests/test_tool_agent_permission_gate.py
```

يجب بعدها إجراء قبول عملي على Windows بمفتاح DeepSeek: رسالة عادية، صورة، ومهمة تستدعي أداة قراءة ثم أداة تتطلب موافقة. لا يُعتبر هذا التقرير دليلًا على قبول حي أو نجاح CI.

## تحديث بعد PR #323 — 15 ديسمبر 2026

- DeepSeek Flash يدعم الآن SSE streaming للنص الظاهر في محادثة VEIO؛ حقول reasoning الداخلية لا تُعرض في المعاينة.
- السجل الموحد يعلن `image_input=true` و`native_tool_calls=true` و`streaming=true` معًا. هذه القدرات مستقلة ولا يلغي تفعيل إحداها الأخريين.
- معاينة البث في UI مؤقتة ولا تُحفظ كسجل محادثة. عند فشل مزود يُمسح الجزء الجزئي قبل إعادة المحاولة أو fallback.
- Anthropic وOllama يظلان غير معلنين كـstreaming. Groq GPT-OSS مستثنى من SSE في هذا المسار للحفاظ على معالجة tool-call الخاصة به.
- لا توجد نتيجة اختبار API حقيقي أو قبول Windows بعد؛ تشغيلات Actions بعد دمج PR #323 انتهت بوظائف بلا Steps أو Logs، فلا تعتبر ناجحة ولا تثبت فشل الكود.


## تحديث — فحص الحساب وبيانات الموديلات (16 ديسمبر 2026)

- أضيف `probe_deepseek_account()` لفحص `GET /models` و`GET /user/balance` باستخدام `DEEPSEEK_API_KEY` محليًا. يرجع معرفات الموديلات وبياناتها المعروفة وحالة الرصيد من دون تخزين المفتاح أو عرضه. الفحص يقبل `https://api.deepseek.com` فقط، ويستخدم HTTP client يرفض كل تحويلات 30x حتى لا تنتقل ترويسة Bearer إلى origin آخر.
- يقرأ فحص الموديل الفردي البيانات التي يرجعها /models: الاسم، والسياق، وحد الإخراج، ووسائط الإدخال/الإخراج، ومستويات التفكير، وواجهات API المعلنة. لا يحوّل هذه البيانات إلى قدرة متحققة قبل نجاح طلب الحساب.
- يطابق فحص الموديل معرف `id` الفعلي حرفيًا؛ لا يخلط بين Flash وPro ولا يفترض أن أحدهما alias للآخر.
- أضيف زر **فحص حساب DeepSeek** في Settings. يعمل الفحص في Qt worker منفصل ويعرض النماذج المتاحة وحالة الرصيد فقط؛ لا يُعرض المفتاح.
- تحسين مسار الصور: اكتشاف JPEG/PNG/GIF/WebP من توقيع البايتات الفعلي، وحد 600 صورة، وحد 32 MiB للصورة المضمنة، وحد 47 MiB محلي لجسم رسائل الصور والنص بعد التحويل.
- الاختبارات الجديدة تستخدم صورة PNG صحيحة بدل عينات Base64 غير صالحة على أنها صورة.

لم يتم إجراء فحص بمفتاح المستخدم الفعلي أو اختبار Windows يدوي. كما أن وظائف GitHub Actions لهذا الفرع لا توفر Logs أو Steps قابلة للفحص، لذلك لا تُعتبر نتائجها إثباتًا لنجاح أو فشل الاختبارات.
