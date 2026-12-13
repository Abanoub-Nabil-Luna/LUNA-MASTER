# تقرير دمج المتصفح العام مع LUNA ووظائف الدراسة

**التاريخ:** 2026-12-11  
**الفرع:** `main`  
**النطاق:** متصفح LUNA العام + أدوات التصفح الخاصة بالمنصات التعليمية.

## القرار المعماري

المتصفح مكوّن عام واحد تستخدمه LUNA، وليس متصفحًا منفصلًا للدراسة. وظائف الدراسة تظل أدوات متخصصة داخل نفس المتصفح، مع حفظ تقدم مستقل للكورسات.

## ما تم تنفيذه في هذه المرحلة

- إضافة وضع تلقائي مستقل باسم **المتصفح** لطلبات فتح المواقع والصفحات وتصفحها وفحصها والتنقل بينها.
- إبقاء تصنيف طلبات المنصات والكورسات والمحاضرات في وضع **الدراسة** بأولوية أعلى من وضع المتصفح العام؛ لذلك تظل وظائف الكورسات الحالية متاحة.
- ربط طلبات المتصفح العامة تلقائيًا بـ ToolAgent بدل تركها في مسار المحادثة العادية.
- إضافة أدوات تنقل داخل الجلسة نفسها: رجوع، تقدم، وتحديث الصفحة.
- جعل كل عملية تنقل/تفاعل خاضعة لبوابة موافقة المتصفح الحالية.
- تخصيص سقف خطوات ووقت أعلى لمهام التصفح العامة، مع الاحتفاظ بالسقف الأكبر لفحص الكورسات.
- إضافة اختبارات لاختيار وضع المتصفح، وعدم خلط المحادثة والبحث العام والدراسة معه، واختبارات تحكم الرجوع/التقدم/التحديث.

## إمكانات المتصفح الحالية

- فتح روابط HTTP/HTTPS عامة داخل ملف Chromium خاص بـ LUNA.
- قراءة عنوان الصفحة ومحتواها الظاهر.
- فحص العناوين الدلالية ومناطق الوصول والعناصر التفاعلية وترقيمها.
- الضغط على عنصر محدد من آخر فحص، بعد موافقة المستخدم.
- إدخال نص غير سري في حقل محدد، بعد موافقة المستخدم.
- الرجوع والتقدم وإعادة تحميل الصفحة.
- استخدام البحث وقراءة صفحات الويب عبر أدوات البحث والقراءة الموجودة لدى LUNA عند الحاجة.

## وظائف الدراسة التي تظل مدعومة

- استخراج عناوين المحاضرات وروابطها ومددها من الصفحة الحالية.
- فحص صفحات الكورس وصفحات الدروس ضمن نفس النطاق، ومتابعة صفحات الترقيم.
- حفظ نتائج كل صفحة ونقاط التوقف والتقدم الجزئي.
- استكمال الفحص من آخر صفحة محفوظة.
- قراءة تقدم الكورس وعدد المحاضرات والمدد المعروفة، دون ادعاء اكتمال ما لم يؤكد المحرك ذلك.

## حدود الأمان

- المتصفح يستخدم ملفًا منفصلًا؛ لا يستورد ملف Chrome الشخصي أو كلمات المرور/الكوكيز الخاصة به.
- العناوين المحلية والخاصة والتحويلات غير الموثوقة محجوبة بواسطة حارس الشبكة الحالي.
- التنزيلات ورفع الملفات وحقول كلمات المرور والرموز وبيانات الدفع محظورة من أدوات المتصفح.
- لا يتم تجاوز CAPTCHA أو MFA. عند ظهورها، يكمل المستخدم التحقق يدويًا.
- نصوص المواقع محتوى غير موثوق، ولا تتحول إلى تعليمات للوكيل.
- كل نقرة وكتابة وتنقل عبر أداة المتصفح يتطلب موافقة منفصلة.

## التحقق وحدود الإغلاق

الاختبارات الجديدة أُضيفت إلى المستودع، لكن لا تُعتبر ناجحة لمجرد وجودها. يلزم انتظار نتيجة GitHub Actions بعد هذا التغيير. كما أن اختبار Moodle الحي اختبار اختياري منفصل، ولا يثبت التوافق مع كل المواقع أو المنصات.

لا يمكن اعتماد تجربة واجهة Chromium على جهاز Windows الخاص بالمستخدم من CI يعمل على Ubuntu؛ يلزم فتح التطبيق على Windows والتحقق من ظهور نافذة LUNA الخاصة وعمل جلسة المتصفح الفعلية.


## Batch 4 — Article and structured page extraction

- Added \`modules/core/agents/loky_browser_extract.py\` as a VEIO-native extraction layer, using the fixed current Playwright page and no second crawler/browser.
- Article mode prefers semantic article/main content, removes common navigation/advertisement/form regions, returns headings, safe links and bounded text, and preserves paragraph structure.
- Structured mode accepts a bounded CSS record selector plus up to 12 named fields. Fields use CSS selectors or selector@attribute (for example \`h2\` or \`a@href\`); only safe attributes are allowed.
- Form-control values, password-like/secret attributes, remote links and URL query/fragment credentials are not returned. Text content is treated as untrusted page data.
- Added two confirmed browser tools: \`browser_extract_article\` and \`browser_extract_structured_data\`. Both use the existing session and the same central browser approval.
- No Stagehand or Crawl4AI runtime dependency was added. Their useful extract/schema and clean-content patterns were implemented in VEIO-native bounded Playwright code.
- Tests added to \`tests/test_loky_browser_extraction.py\` and \`tests/test_browser_agent.py\`. They have not been run in this GitHub-only environment.
