# تشغيل إضافات Python المعزول في VEIO

## الحالة

أُضيف تبويب تجريبي لإضافات Python داخل مركز الإضافات. الاستيراد والفحص والتثبيت لا يشغّلون كودًا. زر التشغيل يظل معطّلًا إن لم يكن محرك Eryx متاحًا أو كانت بوابة الموافقات المركزية غير جاهزة. كل عملية تشغيل تحتاج موافقة منفصلة مربوطة ببصمة الكود والمدخلات.

## المحرك المستخدم — Eryx

لم ننشئ محرك تنفيذ من الصفر. نستخدم مكتبة [Eryx](https://github.com/eryx-org/eryx) الجاهزة، وتحديدًا واجهة Python المنشورة باسم `pyeryx` والمستوردة في الكود باسم `eryx`.

- المصدر الذي راجعناه: `eryx-org/eryx`، commit `b05aae5217fbfcea448ca72671897963b864fd07`.
- API المستخدم فعليًا: `eryx.Sandbox`, `eryx.ResourceLimits`, `Sandbox.execute()`, وحقول النتيجة `result`, `result_error`, `stdout_text`, `stderr_text`.
- الترخيص: MIT OR Apache-2.0.
- الإصدار المثبت في الاعتماد الاختياري: `pyeryx==0.17.1`.
- Eryx يشغّل CPython داخل WebAssembly/WASI، ويبدأ بدون وصول إلى ملفات المضيف أو الشبكة. نحن لا نمرر له volumes أو network أو callbacks أو MCP أو secrets أو env.
- مستندات حدود الموارد: https://docs.eryx.run/latest/book/guide/resource-limits.html

## توافق الجهاز والتنزيل

الحزمة الاختيارية لها Windows x64 wheel بحجم يقارب 43.4 MB، وتتطلب Python 3.12 أو أحدث. لذلك لا تدخل في تثبيت VEIO الأساسي ولا تُنزّل تلقائيًا. ملف `requirements-plugin-runtime.txt` مخصص فقط لـWindows x64 وPython 3.12+.

إعداد التطوير الحالي في GitHub Actions يستخدم Python 3.11؛ ولذلك اختبارات عقد المشغل تستخدم محركًا وهميًا ولا تتطلب تثبيت Eryx. سيظل التشغيل الحقيقي غير متاح في هذه البيئة حتى يتم بناء VEIO على Python متوافق وتجربة الحزمة على Windows فعليًا.

## التحقق من ناشر الحزم — Sigstore

أضفنا مسار استيراد منفصل يقبل حزمة ZIP موقعة من إصدار GitHub. لا ننشئ نظام تشفير خاصًا:

- نستخدم مكتبة [Sigstore Python](https://github.com/sigstore/sigstore-python) الرسمية، الإصدار **4.6.0**، بترخيص Apache-2.0.
- الواجهة المستخدمة هي Bundle.from_json() وVerifier.production() وverify_artifact() مع policy.AllOf.
- السياسة تشترط معًا: GitHub Actions OIDC issuer، حدث release، مستودع owner/repository، اسم Workflow كما في خاصية name، مسار ملف YAML نفسه، ورابط إعداد البناء الذي يطابق المستودع والملف والوسم؛ إضافة إلى مرجع Tag الدقيق مثل refs/tags/v1.2.3.
- Sigstore يتحقق من شهادة التوقيع وسلسلتها الزمنية وسجل الشفافية والتوقيع وبصمة **بايتات ZIP نفسها**. أي اختلاف في الملف أو المستودع أو الـWorkflow أو الحدث أو الوسم يرفض الحزمة.
- Sigstore يعتمد داخليًا على python-tuf لتحديث جذر الثقة؛ لذلك لا نضيف TUF كاعتماد مكرر ولا نكتب آلية توقيع أو تحقق من الصفر.
- الاعتماد اختياري ومنفصل في requirements-plugin-verification.txt، ولا يُثبت في إعداد VEIO الأساسي. يتطلب Python 3.11+.

لإنشاء bundle على مستودع ناشر الإضافة، يمكن استخدام GitHub Action الرسمية [sigstore/gh-action-sigstore-python](https://github.com/sigstore/gh-action-sigstore-python):

~~~yaml
on:
  release:
    types: [published]

jobs:
  sign-plugin:
    runs-on: ubuntu-latest
    permissions:
      contents: write
      id-token: write
    steps:
      - uses: actions/checkout@v4
      # أضف خطوة تجهيز dist/plugin.zip هنا.
      - uses: sigstore/gh-action-sigstore-python@v3.4.0
        with:
          inputs: dist/plugin.zip
          release-signing-artifacts: true
~~~

تُرفق الـAction ملف التوقيع مع أصول الإصدار المنشور. في VEIO اختر ملف ZIP وملف .sigstore.json، ثم أدخل المستودع واسم Workflow كما في خاصية name داخل YAML (مثل release)، ومسار الملف مثل .github/workflows/release.yml، ووسم الإصدار. يتحقق VEIO من الاسمين معًا ومن Build Config URI الكامل للمستودع والملف والوسم.

بعد نجاح التحقق فقط، يفحص VEIO محتويات ZIP ويسمح بملفين في الجذر لا غير: veio-plugin.json وplugin.py. يُرفض أي مجلد أو ملف زائد أو مسار traversal أو رابط رمزي أو ملف مضغوط غير مسموح. يتم التحقق مرة أخرى عند التثبيت، ثم يستخدم VEIO نفس مثبّت Eryx الحالي؛ ولا يُشغّل الكود أثناء المعاينة أو التثبيت.

## عقد إضافة VEIO v1

كل إضافة هي مجلد باسم المعرّف يحتوي ملفين فقط:

- `veio-plugin.json`: بيانات وصفية صارمة. الحقول الإضافية أو capabilities غير الفارغة مرفوضة.
- `plugin.py`: مصدر UTF-8 واحد يعرّف `main(payload)`.

لا توجد آلية `pip install` أو تثبيت dependencies من الإضافة. الإصدار الأول يسمح باستخدام المكتبة القياسية داخل بيئة Python الضيفة فقط.

الحدود الحالية:
- وقت التنفيذ: 5 ثوانٍ.
- ذاكرة WASM: 128 MiB.
- حجم مصدر الإضافة: 256 KiB.
- مدخلات JSON: 32 KiB.
- نتيجة JSON: 64 KiB.
- معاينة الكود في الواجهة: حتى 8,000 حرف.

تتم قراءة النتيجة من حقول Eryx الفعلية؛ لا نفترض أن `stdout` نص عادي، إذ يعيد Eryx الحقول الثنائية مع خصائص `stdout_text` و`stderr_text` المفكوكة.

## الموافقات

- بعد إدخال JSON، يحسب VEIO بصمة SHA-256 للكود وبصمة أخرى للمدخلات.
- تظهر للمستخدم هوية الإضافة والإصدار والبصمتان وحدود التشغيل.
- موافقة المستخدم تُسجل في `PermissionManager` المركزي تحت صلاحية مستقلة `plugin_execute`، بخيار مرة واحدة وربط حرفي بوصف العملية.
- قبل استهلاك الموافقة، يعيد المشغل قراءة المصدر ويقارن بصمات الكود والمدخلات. أي تغيير أو انتهاء أو رفض يمنع التنفيذ.
- الإيقاف الطارئ أو غياب بوابة الموافقات يمنع التشغيل.
- لا يتم منح الإضافة قدرة ملفات أو شبكة أو متغيرات بيئة أو MCP أو أدوات VEIO.

## ما الذي لم نفعّله بعد؟

- الاستيراد المحلي ما زال متاحًا للمجلدات التي يختارها المستخدم، لكنه لا يثبت هوية ناشر. مسار ZIP الموقّع هو المسار الموصى به للحزم المنشورة من GitHub.
- لا يوجد تثبيت تلقائي أو بحث/تنزيل تلقائي لحزم Python من السوق؛ المستخدم يختار ملف ZIP وملف Sigstore bundle بنفسه ويحدد هوية الناشر المتوقعة.
- Sigstore يثبت أصالة الملف وسياق Workflow المحدد، لكنه لا يثبت أن الكود آمن أو خالٍ من السلوك الضار. مراجعة الكود والموافقة قبل التثبيت تظلان مطلوبتين.
- مسار الإصدار الحالي يقيّد المستودع وملف Workflow وحدث release ووسم Tag، لكنه لا يطبق سياسة TUF خاصة بكتالوج VEIO أو حماية مستقلة من إعادة تثبيت إصدار قديم موقّع. اختيار الوسم يظل مسؤولية المستخدم.
- لا نُضمّن Sigstore في تثبيت VEIO الأساسي. إذا لم يكن مثبتًا، يظل الاستيراد الموقّع معطّلًا برسالة واضحة؛ ولا يوجد fallback غير آمن. لتفعيله يدويًا في بيئة التطوير: `python -m pip install -r requirements-plugin-verification.txt`.
- هذا عزل WebAssembly داخل عملية VEIO، وليس Windows AppContainer أو عملية نظام تشغيل منفصلة. يظل اختبار Eryx على Windows وتدقيق تحديثاته مطلوبين قبل تعميم الميزة.
- إذا لم يتوفر Eryx، لا يوجد fallback إلى subprocess أو import محلي.

## لماذا لم ننسخ محرك Borg؟

راجعنا [Borg](https://github.com/adelphidata/borg)، وبالأخص `crates/plugins/src/wasm/` بترخيص MIT. لديه تصميم متقدم لتوقيع الناشر وSHA-256 وHMAC محلي والتحقق الساكن وقدرات WASM، لكنه يستقبل إضافات أدوات مبنية كملفات WASM بواجهة ABI خاصة، وليس ملفات Python. لم نضف Rust/Wasmtime crate كاملًا إلى تطبيق PySide6 لأن Eryx هو محرك موجود ومخصص مباشرة لتشغيل Python داخل WASM. استخدمنا Sigstore فعليًا للتحقق من حزم GitHub Actions لأن واجهته تدعم ملفات Python مباشرةً وبصورة أقرب لاحتياج VEIO. يظل Borg مرجعًا لتصميم حزم WASM الموقعة إذا انتقل VEIO مستقبلًا إلى ABI موحد لملفات WASM.

## الملفات

- `modules/core/loky_plugin_runtime.py`: طبقة ربط رفيعة مع Eryx؛ لا تنفذ كود الإضافة داخل Python الخاص بالمضيف.
- `modules/ui/veio_extensions_center.py`: تبويب الفحص والتثبيت والاستعراض والتشغيل.
- `modules/foundation/contracts.py` و`permissions.py`: صلاحية مركزية جديدة `plugin_execute` عالية الخطورة.
- `main.py`: ربط الموافقة مع `ExecutionGate` واستهلاكها مرة واحدة.
- `tests/test_plugin_runtime.py`: اختبارات العقد والتحقق من الملفات والموافقة وعدم الاستيراد داخل المضيف، باستخدام محرك وهمي.
- `requirements-plugin-runtime.txt`: الاعتماد الاختياري لـWindows x64/Python 3.12+.
- `modules/core/loky_plugin_signatures.py`: تحقق Sigstore من هوية GitHub وتوقيع الأرشيف، وفحص ZIP وتوجيهه إلى مثبّت VEIO الحالي.
- `requirements-plugin-verification.txt`: اعتماد Sigstore الاختياري لـPython 3.11+، ويجلب python-tuf ضمن اعتماديته.
- `tests/test_plugin_signatures.py`: اختبارات سياسة الهوية، رفض الحزم والتوقيعات غير المطابقة، ومنع ZIP غير المسموح.
