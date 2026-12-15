# مركز التطبيقات والاتصالات في VEIO — 15 ديسمبر 2026

## النتيجة

أضيفت صفحة موحدة داخل **إدارة VEIO** بثلاثة أقسام:

- **التطبيقات:** بطاقات قابلة للبحث والتصنيف، وحالة الاتصال، وزر `+` يفتح صفحة التفاصيل والمصادقة.
- **نماذج الذكاء:** بطاقات لاختيار نماذج المزودين الموجودة في محرك VEIO، مع حفظ مفتاح المزود محليًا.
- **Skills وPlugins:** إعادة استخدام متجر المهارات واستيراد Claude Plugins ومدير إضافات Python الموجودين؛ لا يوجد Loader ثانٍ ولا تنفيذ تلقائي لمحتوى المهارات.

فتح الصفحة لا يبدأ طلب شبكة ولا يثبت إضافة. كل بطاقة تعرض عنوان الخادم أو نوع الاعتماد والصلاحيات والمتطلبات قبل بدء الربط.

## التطبيقات المدرجة

| الخدمة | طريقة الربط | حالة الدعم |
|---|---|---|
| Linear | OAuth 2.1 / DCR | نقطة قراءة فقط `/readonly` |
| Atlassian Rovo | OAuth 2.1 | يعتمد على صلاحيات حساب Atlassian |
| Notion | OAuth 2.1 / DCR | يختار المستخدم الصفحات وقواعد البيانات |
| Google Gmail | OAuth Client ثابت | قراءة فقط عبر `/mcp/v1self` |
| Google Drive | OAuth Client ثابت | قراءة فقط عبر `/mcp/v1self` |
| Google Calendar | OAuth Client ثابت | قراءة فقط عبر `/mcp/v1self` |
| Google Docs | OAuth Client ثابت | قراءة فقط عبر `/mcp/v1self` |
| Google Sheets | OAuth Client ثابت | قراءة فقط عبر `/mcp/v1self` |
| Google Tasks | OAuth Client ثابت | قراءة فقط عبر `/mcp/v1self` |
| Google Slides | OAuth Client ثابت | قراءة فقط عبر `/mcp/v1self` |
| Google Chat | OAuth Client ثابت | نطاقات قراءة فقط عبر `/mcp/v1self` |
| Google People | OAuth Client ثابت | قراءة جهات الاتصال/الدليل عبر `/mcp/v1` |
| Slack | Slack App مسجّل + OAuth | يحتاج Client ID/Secret الخاصين بالتطبيق |
| Asana V2 | MCP App مسجّل + OAuth | يحتاج Client ID/Secret وتحديد مساحات العمل؛ DCR غير مدعوم |
| GitHub | Fine-grained PAT | العميل الحالي للقراءة فقط |
| Figma | موافقة مزود | لا يظهر تسجيل دخول وهمي قبل اعتماد VEIO |
| Vercel | موافقة مزود | لا يظهر تسجيل دخول وهمي قبل اعتماد VEIO |
| MCP مخصص | HTTPS + OAuth أو API Key | إضافة إعداد، ثم اختبار صريح للاتصال |

**ملاحظة Google:** يستخدم SDK الخاص بVEIO المسار `/mcp/v1self` للخدمات التي توفره لأن عميل MCP الحالي لا يعرض form elicitation. هذا المسار محدود؛ قد لا يعرض الأدوات التي تتطلب موافقة إضافية داخل تدفق الاستدعاء. People يظل على `/mcp/v1` لأن خادمه لا يستخدم form elicitation. كل خدمة مستقلة في قائمة الأدوات ولها جلسة OAuth منفصلة، بينما يمكنها مشاركة OAuth Client ID/Secret نفسه.

**ملاحظة Slack:** خادم Slack لا يستخدم Dynamic Client Registration في هذا المسار؛ لذلك يطلب VEIO Client ID/Secret لتطبيق Slack الذي ينشئه المستخدم. لا يُعرض على أنه «تسجيل دخول بضغطة واحدة» قبل إنشاء التطبيق وإضافة عنوان الرجوع المحلي.

## النماذج

| بطاقة | معرّف API المختار | ما يفعله VEIO الآن |
|---|---|---|
| GPT-6.3 Astra | `gpt-6.3-astra` | Chat Completions مع `reasoning_effort` و`max_completion_tokens` |
| Claude Opus 5.5 | `claude-opus-5-5` | موصل Anthropic Messages الحالي |
| Gemini 3.8 Flash | `gemini-3.8-flash` | موصل Gemini الحالي |
| DeepSeek Flash | `deepseek-flash` | موصل DeepSeek الحالي |
| Groq GPT-OSS 20B | `openai/gpt-oss-20b` | موصل Groq الحالي |
| NVIDIA NIM | `nvidia/nemotron-3-ultra-550b-a55b` | موصل NVIDIA الحالي |
| Mistral Small | `mistral-small-latest` | موصل Mistral الحالي |
| Qwen4 Max | `qwen4-max` | موصل DashScope الحالي |

**حدود Astra المعلنة بوضوح:** النموذج حقيقي في OpenAI API، لكن ربط VEIO الحالي يستخدم Chat Completions فقط. لم يتم بعد ربط خصائص Responses المتقدمة مثل الفيديو والاستدلال المستمر والأدوات المستضافة أو native tool calling في مسار OpenAI. حفظ المفتاح واختيار النموذج لا يرسلان طلبًا تجريبيًا مدفوعًا تلقائيًا.

## حماية بيانات الدخول والموافقات

- أُضيف `app_credentials.py` لتخزين مفاتيح التطبيقات والنماذج داخل `%LOCALAPPDATA%/VEIO/credentials/apps.bin` باستخدام Windows DPAPI لحساب Windows الحالي.
- لا تُخزّن قيمة API Key أو OAuth Client Secret داخل `integrations.json`; تُحفظ أسماء متغيرات البيئة فقط، ثم تُستعاد القيم من مخزن DPAPI قبل بناء IntegrationHub وModelRouter.
- على الأنظمة غير Windows لا يوجد fallback نصّي صريح لهذا المخزن؛ يفشل حفظ الأسرار بدل تخزينها بلا تشفير.
- رموز OAuth لخوادم MCP تستمر في استخدام مخزن OAuth الحالي المشفر بـDPAPI.
- قبل بدء OAuth أو اختبار MCP، تعرض الواجهة الصلاحيات والعنوان وتطلب موافقة، ثم تطلب من بوابة VEIO إذن شبكة لمرة واحدة مربوطًا بوصف `tools/list`.
- موافقة تسجيل الدخول لا تعني السماح لكل الأدوات؛ كل أداة تظل تحت بوابة الموافقات المركزية.
- حالة «جلسة دخول محفوظة» تعني أن رمزًا محفوظًا موجود، ولا تعني أن الخادم متصل الآن أو أن الرمز اختُبر في هذه اللحظة.

## متطلبات أول تشغيل

1. **Google:** أنشئ OAuth Client لتطبيق AI agent، فعّل APIs المطلوبة، وأضف عنوان الرجوع المحلي الظاهر في نافذة الربط. أدخل Client ID/Secret مرة واحدة؛ ستستخدمها بقية بطاقات Google.
2. **Slack:** أنشئ Slack App، فعّل MCP/OAuth المطلوبين، وسجّل عنوان الرجوع المحلي.
3. **Asana:** أنشئ MCP app من Developer Console، أضف عنوان الرجوع، وحدد التوزيع على مساحات العمل. يحتاج Client ID/Secret؛ VEIO يقرأ Protected Resource Metadata لإضافة `resource` في OAuth.
4. **GitHub:** أنشئ Fine-grained token بصلاحيات القراءة التي يحتاجها العميل الحالي، ثم الصقه في بطاقة GitHub.
5. **Linear / Atlassian / Notion:** سجّل الدخول ووافق على شاشة المزود؛ قد تختلف الشاشات حسب نوع الحساب وسياسات المؤسسة.
6. **MCP مخصص:** أضف HTTPS endpoint موثوقًا، ثم استخدم API Key أو OAuth. إضافة الإعداد لا تبدأ الاتصال؛ اختبار الاتصال يحتاج موافقة منفصلة.

## الملفات والتغطية الجديدة

- `modules/ui/veio_apps_center.py` — واجهة التطبيقات والنماذج ودمج متجر المهارات.
- `modules/core/integrations/app_credentials.py` — مخزن الاعتمادات المشفر، مع طبقة توافق الاسم القديم `modules/core/app_credentials.py`.
- `tests/test_app_credentials.py` — اختبارات مخزن الاعتمادات.
- `tests/test_model_router_astra.py` — عقد توجيه Astra.
- `tests/test_veio_apps_center_contract.py` — عقود الواجهة وOAuth والموافقات.
- `main.py` — تهيئة مخزن الاعتمادات وربط صفحة التطبيقات داخل Settings.
- `VEIO.spec` — تضمين وحدة الاعتمادات في حزمة Windows.

## ما لم يتم إثباته بعد

لم أعتبر أي حساب «متصلًا فعليًا» من مجرد وجود البطاقة أو نجاح فحص الكود. لا بد من تشغيل الاختبارات، وبناء حزمة Windows، وتجربة OAuth بحسابات حقيقية، والتحقق من الأدوات التي يعلنها كل مزود. Actions/CI وWindows device build لم يتم اعتمادها بعد في هذا التغيير، وأي خدمة تتطلب إعدادًا أو موافقة من المزود تظل معلّمة بذلك.
