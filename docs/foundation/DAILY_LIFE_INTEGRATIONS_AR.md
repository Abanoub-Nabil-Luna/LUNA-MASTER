# تكاملات الحياة اليومية في VEIO

## الهدف والنطاق

يجمع هذا الدليل مكونات متجر VEIO التي تساعد في التنظيم اليومي والعمل والتعلم والميزانية والمنزل والملاحظات. المتجر لا يثبت خوادم خارجية تلقائيًا ولا يطلب بيانات حساباتك عند فتحه. بطاقة التكامل الخارجي تملأ نموذج MCP فقط؛ يجب أن تثبّت الخدمة وتشغّلها وتراجع العنوان ثم تضغط «إضافة الخادم» بنفسك.

يستخدم VEIO حاليًا عميل MCP عبر **Streamable HTTP** مع موافقة مركزية لكل عملية شبكة/أداة. لا يوجد تشغيل لخوادم MCP عبر STDIO أوامر محلية من داخل مركز الإضافات.

## قدرات مدمجة تعمل دون إعداد خدمة خارجية

| البطاقة | ما الذي تساعد فيه | طريقة الاستخدام |
|---|---|---|
| تذكيرات ومواعيد LUNA | تذكير لمرة واحدة أو تكراري، عرض التذكيرات وإلغاء تذكير محدد | مهارة `holix-cron` ومدير التذكيرات المحلي. الإنشاء والإلغاء يحتاجان موافقتك؛ لا يوجد تشغيل مهام Agent عشوائية في الخلفية. |
| العادات والروتين اليومي | تذكيرات عامة للاستراحة والحركة والنوم وشرب الماء وعادات تختارها | يعيد استخدام `holix-cron`. لا يحتاج متعقبًا صحيًا أو حسابًا خارجيًا، ولا يقدم تشخيصًا أو علاجًا طبيًا. |
| التواصل والرسائل | مسودات بريد ورسائل، تحديثات تقدم، ملخصات أسبوعية، FAQs، متابعات واجتماعات | مهارة `internal-comms` المكيّفة من Anthropic. تصوغ فقط ولا ترسل أو تنشر. |
| مدرس المذاكرة الذكي | فهم المادة، شرح منظم، اختبار من المصدر، تصحيح، بطاقات ومراجعة متباعدة | مهارة `study-guide-tutor` المكيّفة من مشروع Study Guide Tutor. سكريبتات المصدر ومشغل HTML التفاعلي لم يتم نقلهما أو تشغيلهما. |
| بحث ومقارنة يومية | بحث ويب، مقارنة معلومات ومصادر وادعاءات | يعيد استخدام `web-researcher` و`evidence-first-research` الموجودتين. |
| تخطيط السفر والرحلات | مقارنة وجهات وأماكن إقامة ونقل، إعداد برنامج رحلة وروابط مصادر | يعيد استخدام مهارة البحث. لا يحجز طيرانًا أو فندقًا ولا يدفع نيابة عنك. تحقق من الأسعار والتوافر عند مزود الخدمة. |
| مساعد التسوق والمقارنة | مقارنة منتجات ومواصفات وأسعار ومراجعات وبدائل | يعيد استخدام مهارة البحث والبحث عن المنتجات المتاح في VEIO. لا يشتري أو يشارك بيانات دفع. |
| الملفات والمستندات | قراءة وكتابة ومعالجة PDF وWord وExcel وPowerPoint والنصوص | اختصارات للمهارات المدمجة `pdf` و`docx` و`xlsx` و`pptx` و`markitdown`. |

## تكاملات أصلية داخل VEIO

**GitHub — قراءة فقط**
- يستخدم VEIO عميل GitHub المدمج في `luna_integrations.py` مع متغير `GITHUB_TOKEN`.
- العمليات الحالية: قراءة معلومات المستودعات والقضايا وPull Requests والمجلدات والملفات النصية. لا يكتب ملفات أو ينشئ أو يدمج Pull Requests.
- أنشئ Fine-grained Personal Access Token بصلاحيات Metadata وContents وIssues وPull requests للقراءة فقط. احفظه في البيئة باسم `GITHUB_TOKEN`، وليس في `integrations.json`.
- مرجع GitHub MCP Server الرسمي: https://github.com/github/github-mcp-server (MIT). بطاقة VEIO الحالية تستخدم عميل REST الأصلي ولا تدّعي أنها تشغّل ذلك الخادم.

**Google Calendar — قراءة فقط**
- يستخدم VEIO تكامل OAuth أصليًا مع Google Calendar API والنطاق `calendar.readonly`.
- ضع ملف OAuth Desktop App JSON خارج المستودع واجعل `LUNA_GOOGLE_OAUTH_CLIENT_FILE` يشير إلى مساره، وثبّت الاعتمادات الاختيارية من `requirements-optional.txt`.
- لا ينشئ التكامل أحداثًا ولا يحررها ولا يحذفها. كل طلب قراءة يمر عبر موافقة الشبكة المركزية.
- وثائق Google: https://developers.google.com/calendar/api

## خدمات خارجية قابلة للربط عبر MCP

كل العناوين أدناه قوالب محلية افتراضية. الخدمة يجب أن تكون مثبتة وشغالة على جهازك أو على شبكة موثوقة، وأي مفتاح أو كلمة مرور يبقى في متغير بيئة الخادم أو متغير البيئة المحلي الذي تشير إليه خانة MCP. لا تضع السر داخل URL أو داخل `integrations.json`.

| الخدمة | ما الذي تضيفه | عنوان MCP الافتراضي في VEIO | متطلبات الخدمة |
|---|---|---|---|
| Google Workspace | Gmail وDrive وCalendar وTasks وContacts | `http://127.0.0.1:8321/mcp` | OAuth Client وPython 3.12+ كخدمة منفصلة و`MCP_BEARER_TOKEN`. المشروع غير رسمي ولا يتبع Google. |
| Obsidian | البحث في الملاحظات وقراءتها وتحريرها وإدارة الوسوم والخصائص | `http://127.0.0.1:3010/mcp` | إضافة Obsidian Local REST API، قيمة `OBSIDIAN_API_KEY`، وتشغيل `MCP_TRANSPORT_TYPE=http` و`MCP_HTTP_PORT=3010`. |
| Actual Budget | مراجعة الميزانية والحركات والتصنيفات والاتجاهات | `http://127.0.0.1:3600/http` | خادم Actual Budget، إعداد `ACTUAL_SERVER_URL` وبيانات الدخول، مع `MCP_SSE_AUTHORIZATION` في خدمة MCP. المسار الافتراضي للخادم هو `/http` وليس `/mcp`. |
| Home Assistant | حالة الأجهزة والإضاءة والمناخ والمشاهد والأتمتة المنزلية | `http://127.0.0.1:47821/` | `HA_URL` و`HA_TOKEN` و`MCP_SECRET`. المشروع واسع الصلاحيات ويتحكم بأجهزة المنزل. ترخيصه AGPL-3.0. |
| Firecrawl | بحث الويب واستخراج الصفحات وتحويلها إلى نص/بيانات | `https://mcp.firecrawl.dev/v2/mcp` | خادم Hosted رسمي. الخطة المجانية بلا مفتاح توفر search وscrape وparse فقط؛ الأدوات الإضافية تحتاج API key أو OAuth. |
| Outlook الشخصي | البريد والتقويم وجهات الاتصال وTo Do | `http://127.0.0.1:8000/mcp` | خدمة مستقلة من `outlook-graph-mcp`، Python 3.10+، تسجيل دخول Device Code، وStreamable HTTP محلي مع Bearer token. حسابات Outlook.com/Hotmail/Live الشخصية فقط. |
| Supabase Local | أدوات تطوير قواعد البيانات والمخطط والسجلات | `http://127.0.0.1:54321/mcp` | Supabase CLI ومشروع محلي يعمل. نسخة CLI تقدم مجموعة أدوات محدودة ولا تدعم OAuth 2.1. لا تستخدمها على إنتاج. |
| Figma Desktop | قراءة سياق التصميمات المفتوحة محليًا | `http://127.0.0.1:3845/mcp` | Figma Desktop وDev Mode وتفعيل Desktop MCP server؛ Dev أو Full seat في خطة مؤهلة. لا يدعم كتابة Canvas. |
| Linear Read-only | قراءة الفرق والمشاريع والتذاكر والتعليقات | `https://mcp.linear.app/mcp/readonly` | Linear API Key بصلاحية Read فقط في ترويسة Bearer؛ لا يحتاج OAuth لهذا المسار. |
| Atlassian | Jira وConfluence وJSM وBitbucket وCompass وLoom | `https://mcp.atlassian.com/v2/mcp` | خادم Atlassian الرسمي؛ OAuth 2.1 أو Personal API Token Basic عند سماح مسؤول المؤسسة. |
| Linear (Read-only) | البحث في الفرق والمشاريع والتذاكر والتعليقات | `https://mcp.linear.app/mcp/readonly` | Linear API Key بصلاحية Read فقط في `Authorization: Bearer`؛ لا يحتاج OAuth في هذا المسار. |

### Figma Desktop — خادم Figma المحلي
- الوثائق: https://developers.figma.com/docs/figma-mcp-server/
- افتح Figma Desktop وملف Design، فعّل Dev Mode بـShift+D، ثم فعّل **Enable desktop MCP server**.
- يعمل الخادم محليًا على `http://127.0.0.1:3845/mcp`. لا نستخدم الخادم المستضاف `https://mcp.figma.com/mcp` لأن Figma يقصره على العملاء المعتمدة في كتالوجه ويطلب من العملاء الجديدة التقدم عبر قائمة انتظار.
- Desktop MCP لا يدعم الكتابة إلى Canvas أو إرسال UI إلى Figma. لا يحتاج سرًا في VEIO، ويظل على loopback فقط.

**Linear — الخادم الرسمي**
- الوثائق: https://linear.app/docs/mcp
- المسار المختار للبطاقة هو `https://mcp.linear.app/mcp/readonly`؛ هذا المسار لا يعرض أدوات كتابة.
- أنشئ API Key في Linear بصلاحية **Read** فقط واحفظ قيمته في `VEIO_LINEAR_READONLY_TOKEN` ببيئة VEIO. يرسل العميل المفتاح في ترويسة Bearer.
- لا تستخدم مفتاحًا بصلاحية Write مع هذا القالب، ولا تستبدل مسار `/readonly` بالمسار العام إن كان المطلوب قراءة فقط.

**Atlassian — الخادم الرسمي**
- المصدر: https://github.com/atlassian/atlassian-mcp-server
- الترخيص Apache-2.0، والـendpoint الموصى به `https://mcp.atlassian.com/v2/mcp`.
- يدعم OAuth 2.1 أو API Token إذا فعّل مسؤول المؤسسة هذه الطريقة. بالنسبة إلى Personal API Token، كوّن النص `email:api_token` إلى Base64 واحفظ Base64 فقط في `VEIO_ATLASSIAN_BASIC_TOKEN`. يرسل VEIO `Authorization: Basic <value>`.
- استخدم أقل scopes ممكنة. لا تحفظ البريد أو التوكن الخام في `integrations.json`. قد يدعم الخادم الإنشاء والتعديل والحذف، لذلك راجع صلاحيات المستخدم قبل استخدام أي أداة.

**Slack — الخادم والمهارات الرسمية**
- الخادم: https://docs.slack.dev/ai/slack-mcp-server/
- العنوان `https://mcp.slack.com/mcp` يستخدم Streamable HTTP، لكنه يتطلب Slack App مسجلًا بمعرّف ثابت وClient ID/Secret وOAuth، وموافقة مسؤول مساحة العمل. لا يدعم Dynamic Client Registration؛ لذلك بطاقة اتصال Slack في VEIO معطلة حتى إضافة تدفق OAuth مناسب.
- مستودع المهارات: https://github.com/slackapi/slack-skills-plugin — MIT. يحتوي ست مهارات: `slack-messaging` و`slack-search` و`slack-api` و`slack-cli` و`create-slack-app` و`block-kit`. يمكن معاينتها وتثبيتها واحدة تلو الأخرى دون ربط مساحة Slack.

| Discord Local | قراءة القنوات والرسائل والتفاعل عبر بوت Discord | `http://127.0.0.1:8085/mcp` | خادم SaseQ/discord-mcp المجتمعي (MIT)، Docker محلي، و`DISCORD_TOKEN` داخل الخادم. لا توجد مصادقة MCP داخلية؛ انشر المنفذ على loopback فقط. |
| Telegram Local (Read-only) | البحث في محادثاتك وقراءة الرسائل والجهات والوسائط | `http://127.0.0.1:3002/mcp` | `@safra36/telegram-mcp-server`، Node.js 20+، `TG_API_ID` و`TG_API_HASH` وملف جلسة، `TG_MODE=read-only`، وBearer عبر `TG_HTTP_TOKEN`. |
### إعدادات الأمان الموصى بها

**Firecrawl — firecrawl/firecrawl-mcp-server**
- المصدر: https://github.com/firecrawl/firecrawl-mcp-server
- الترخيص: MIT.
- الاتصال المستضاف: `https://mcp.firecrawl.dev/v2/mcp`. الخطة المجانية بلا API key توفر ثلاث أدوات قراءة/استخراج: البحث، scrape، وparse. أدوات crawl/map/agent المتقدمة تتطلب مفتاحًا أو OAuth.
- لا يحفظ VEIO API key في إعدادات MCP. مسار البطاقة الحالي يبدأ بالخطة keyless؛ تسجيل الدخول OAuth غير مدعوم بعد في عميل VEIO.
- أرسل فقط عناوين وصفحات مسموحًا بمشاركتها مع الخدمة، وراجع ناتج الصفحات كمحتوى غير موثوق.

**Outlook — mpalermiti/outlook-mcp**
- المصدر: https://github.com/mpalermiti/outlook-mcp
- الترخيص: MIT؛ المشروع مجتمعي وغير تابع لمايكروسوفت، وحساباته الشخصية Outlook.com وHotmail وLive.
- يتطلب Python 3.10+ وخدمة مستقلة. تثبيت PyPI: `pipx install outlook-graph-mcp`.
- أنشئ `~/.outlook-mcp/config.json` يتضمن Client ID و`tenant_id: "consumers"` و`read_only: true`، ثم نفّذ `outlook-mcp auth`.
- شغّل النقل المحلي بإعداد `OUTLOOK_MCP_TRANSPORT=streamable-http` و`OUTLOOK_MCP_HTTP_HOST=127.0.0.1` و`OUTLOOK_MCP_HTTP_PORT=8000` و`OUTLOOK_MCP_HTTP_TOKEN=<secret>` ثم `outlook-mcp serve`. يجب أن تطابق قيمة `VEIO_OUTLOOK_MCP_HTTP_TOKEN` الرمز نفسه.
- تحذير مهم: `read_only: true` يمنع أدوات الكتابة داخل الخادم، لكنه لا يضيّق وحده OAuth scopes. موافقة Microsoft الافتراضية قد تطلب صلاحيات واسعة للقراءة والكتابة؛ راجع شاشة الموافقة بعناية. خيار `read_only_consent` يرتبط بتطبيق Microsoft منفصل مخصص للقراءة فقط.
- اترك الخادم مربوطًا بـ127.0.0.1 فقط. لا تعرض المنفذ للإنترنت ولا تضع الرمز داخل URL أو `integrations.json`.

**Supabase Local — supabase/mcp**
- المصدر: https://github.com/supabase/mcp
- الترخيص: Apache-2.0.
- ابدأ Supabase محليًا من CLI، ثم استخدم `http://127.0.0.1:54321/mcp`. نسخة CLI الحالية توفر مجموعة أدوات محدودة ولا تستخدم OAuth 2.1.
- لا تستخدم هذا الإعداد ضد مشروع إنتاج. ابدأ بمشروع تطوير تجريبي، وفعل أقل صلاحيات ممكنة داخل Postgres وRLS قبل إتاحة أدوات الكتابة.

**Discord — SaseQ/discord-mcp (مجتمعي)**
- المصدر: https://github.com/SaseQ/discord-mcp
- الترخيص: MIT.
- خادم Docker يوفر Streamable HTTP محليًا على `127.0.0.1:8085/mcp`. شغّله مع نشر منفذ loopback فقط: `-p 127.0.0.1:8085:8085`؛ لا تستخدم `-p 8085:8085` لأنه ينشره على واجهات المضيف.
- أنشئ Discord Bot منفصلًا وامنحه أقل أذونات ممكنة، ولا تمنحه Administrator. ضع `DISCORD_TOKEN` في بيئة حاوية الخادم وليس داخل VEIO أو `integrations.json`.
- تنبيه: هذا الخادم لا يقدم مصادقة HTTP مدمجة لنقطة MCP. loopback يقلل الوصول الشبكي لكنه لا يحمي من البرامج المحلية على الجهاز؛ لذلك يلزم الحفاظ على بوابة موافقات VEIO وعدم استخدامه على جهاز مشترك أو كشفه على LAN/الإنترنت.

**Telegram — safra36/telegram-mcp-server (حساب شخصي، وليس Bot)**
- المصدر: https://github.com/safra36/telegram-mcp-server
- الترخيص: MIT؛ الحزمة `@safra36/telegram-mcp-server` تتطلب Node.js 20+.
- أنشئ `api_id` و`api_hash` من https://my.telegram.org/apps، ثم ثبّت الخادم بـ`npm install -g @safra36/telegram-mcp-server`.
- خزّن `TG_API_ID` و`TG_API_HASH` و`TG_SESSION` في بيئة الخادم، ثم نفّذ `telegram-mcp-server login` مرة واحدة. ملف الجلسة يمنح وصولًا كاملًا لحسابك؛ عامله ككلمة مرور ولا ترفعه إلى Git أو Drive/OneDrive أو أي مزامنة سحابية.
- قبل التشغيل، اجعل `TG_MODE=read-only`، و`TG_HTTP_HOST=127.0.0.1`، و`TG_HTTP_PORT=3002`، و`TG_HTTP_TOKEN` رمزًا عشوائيًا بطول 16 حرفًا على الأقل. ابدأ الخدمة بـ`telegram-mcp-server start`، وخزّن الرمز نفسه في VEIO باسم `VEIO_TELEGRAM_HTTP_TOKEN`.
- في read-only لا تُسجّل أدوات الكتابة أصلًا. اترك allowlists send/delete/admin فارغة، واستفد من حدود المعدل وميزة log redaction. مع ذلك، قراءة المحادثات نفسها تكشف محتواها للمساعد بعد موافقة VEIO؛ لا تربط الحساب إلا إذا كنت موافقًا على هذا النطاق.

**Google Workspace — snickery/google-accounts-mcp**
- المصدر: https://github.com/snickery/google-accounts-mcp
- الترخيص: MIT.
- README يذكر 51 أداة عبر Gmail وDrive وCalendar وTasks وContacts.
- يستخدم Streamable HTTP وBearer auth على المنفذ 8321 والمسار `/mcp`.
- الخدمة تستمع افتراضيًا على `0.0.0.0`. عند استخدام Docker، اربط المنفذ بالمضيف على loopback فقط مثل `127.0.0.1:8321:8321` أو احجب الاتصالات الواردة بجدار حماية Windows. لا تعرض المنفذ للإنترنت.

**Obsidian — cyanheads/obsidian-mcp-server**
- المصدر: https://github.com/cyanheads/obsidian-mcp-server
- الترخيص: Apache-2.0؛ الإصدار المنشور الذي راجعناه 3.9.0.
- يتطلب إضافة Local REST API داخل Obsidian ومفتاحها. الخادم نفسه يدعم Streamable HTTP.
- ابدأ بـ`OBSIDIAN_READ_ONLY=true`، وعيّن `OBSIDIAN_READ_PATHS` و`OBSIDIAN_DENY_PATHS` لتحديد ما يمكن قراءته. اترك أوامر Obsidian المعتمدة على Command Palette معطلة؛ فهي غير محددة الأثر وقد تكون مدمرة.
- لا تضع `OBSIDIAN_API_KEY` في إعداد VEIO. هذا المفتاح يخص اتصال الخادم بإضافة Obsidian المحلية.

**Actual Budget — agigante80/actual-mcp-server**
- المصدر: https://github.com/agigante80/actual-mcp-server
- الترخيص: MIT.
- الخادم يستخدم المسار الافتراضي `/http` والمنفذ 3600. القالب في VEIO يستخدم `http://127.0.0.1:3600/http`.
- اضبط `MCP_BRIDGE_BIND_HOST=127.0.0.1` لتقليل سطح الشبكة، واضبط وضع القراءة فقط (read-only) عبر `MCP_READ_ONLY=true` عند البداية. في هذا الوضع ينشر الخادم 6 أدوات قراءة فقط ويخفي الأدوات القادرة على الكتابة.
- لا تضف كلمة مرور الميزانية أو Sync ID أو Bearer token إلى عنوان الخدمة أو ملف تكاملات VEIO. لا تفعّل أدوات التعديل أو الحذف إلا بعد مراجعة كل صلاحية والموافقة عليها.

**Home Assistant — driin0/ha-mcp-server**
- المصدر: https://github.com/driin0/ha-mcp-server
- الترخيص: AGPL-3.0. لم ننسخ شفرته إلى VEIO؛ يظهر كخادم خارجي منفصل.
- يستمع على `0.0.0.0` افتراضيًا، ويحتاج `MCP_SECRET` للمصادقة. احجب المنفذ 47821 عن الاتصالات غير الموثوقة بجدار حماية Windows أو اجعل نشره محليًا فقط.
- اضبط `MCP_ENABLE_PHYSICAL_SECURITY=false` قبل الربط لتعطيل أدوات الأقفال والإنذار المادي. راجع كذلك أدوات المستخدمين والإضافات قبل تفعيلها.
- `HA_TOKEN` هو مفتاح الخادم للاتصال بـHome Assistant، بينما `MCP_SECRET` هو الرمز الذي يقدمه عميل VEIO؛ لا تخلط بين الاثنين. واجهة لوحة حالة الخادم لها `UI_SECRET` منفصل.

## بطاقات ظاهرة لكنها مقفولة حاليًا

- **Slack MCP** — خادم Slack الرسمي على `https://mcp.slack.com/mcp` يستخدم Streamable HTTP، لكنه يحتاج تطبيقًا مسجلًا بهوية ثابتة وClient Secret وتدفق OAuth/PKCE وموافقة مسؤول مساحة العمل. عميل VEIO لا يملك تدفق OAuth بعد؛ لذلك بطاقة الاتصال مقفولة. مهارات Slack الست متاحة بشكل منفصل عبر Agent Skills.

- **Trello MCP** — الخادم الرسمي `https://mcp.trello.com/v1` سحابي ويعتمد OAuth 2.0 consent. توثيق Atlassian يؤكد أنه لا يدعم Personal API Tokens لمصادقة MCP؛ بطاقة VEIO مقفولة حتى إضافة OAuth browser flow وتخزين refresh tokens آمنًا. https://github.com/atlassian/trello-mcp-server
- **WhatsApp MCP Stream** — المصدر المجتمعي `loglux/whatsapp-mcp-stream` يستخدم Baileys ويقدم QR ولوحة إدارة وStreamable HTTP، لكن README يصرّح أن مصادقة MCP المدمجة غير موجودة. حماية رفع الملفات الاختيارية ليست حماية لنقطة MCP. البطاقة مقفولة حتى مراجعة بوابة مصادقة مستقلة وحماية لوحة الإدارة والوسائط. https://github.com/loglux/whatsapp-mcp-stream

هذه الخدمات موجودة في المتجر للتخطيط، لكنها لا تملك زر اتصال نشطًا في هذه المرحلة:

- **Slack MCP** — الخادم الرسمي `https://mcp.slack.com/mcp` يستخدم Streamable HTTP، لكنه يحتاج تطبيقًا مسجلًا بمعرّف ثابت وClient Secret وOAuth/PKCE وموافقة مسؤول مساحة العمل. عميل VEIO لا يملك تدفق OAuth بعد؛ لذلك بطاقة الاتصال مقفولة. مهارات Slack الست متاحة منفصلة عن الاتصال.
- **Notion** — الخدمة المستضافة `https://mcp.notion.com/mcp` تتطلب OAuth 2.0 Authorization Code مع PKCE وتجديد الرموز وتخزينًا آمنًا. VEIO لا يطبق هذا التدفق بعد. دليل Notion: https://github.com/makenotion/notion-cookbook/blob/main/docs/mcp-client-integration.md
- **Vercel** — الخادم الرسمي `https://mcp.vercel.com` يستخدم OAuth ويقصر الاتصال على عملاء تمت مراجعتهم واعتمادهم. VEIO غير مدرج في قائمة العملاء التي راجعناها. https://vercel.com/docs/agent-resources/vercel-mcp
- **Remote Desktop Commander** — الخدمة المستضافة beta تستخدم OAuth PKCE وتطبيق جهاز مقترنًا، وتمنح المساعد صلاحيات المستخدم على الملفات والطرفية. المستودع العام يحتوي وثائق وmanifests؛ تنفيذ الخدمة المستضافة proprietary. https://github.com/desktop-commander/remote-desktop-commander
- **Shop MCP** — خادم Shopify الرسمي `https://mcp.shop.com/` يتطلب MCP protocol version `2026-07-28` وOAuth. عميل VEIO الحالي يعلن `2025-03-26`؛ لا يتوفر Checkout أو الدفع داخل VEIO حاليًا. https://github.com/Shopify/shop
- **TinyFish** — مشروع proxy في prerelease ويتطلب Node.js 22+ ومفتاح API عند استخدامه محليًا. لم نفعّله قبل ثبات الإصدار ومراجعة سلوك نقل بيانات الويب. https://github.com/tinyfish-io/tinyfish-mcp-server

## مصدر موجود لكنه غير قابل للاتصال حاليًا

**Mealie — mgummich/mcp-mealie**
- المصدر: https://github.com/mgummich/mcp-mealie
- الترخيص: MIT.
- يوفر أدوات للوصفات وتنظيم الوجبات وقوائم التسوق.
- README الحالي يوضح أن طريقة النقل المدعومة هي **STDIO**. VEIO لا يشغّل عمليات MCP محلية عبر STDIO حاليًا؛ لذلك تعرض بطاقة Mealie المصدر فقط ولا تضع زر اتصال أو إعدادًا غير قابل للعمل. يحتاج ذلك إلى مشروع منفصل لتصميم وتشغيل STDIO داخل عزل وموافقة آمنين.

## ما لم نوصله حتى الآن

- لا توجد مزامنة مباشرة لبيانات Apple Health أو السجلات الطبية أو حسابات مقدمي الرعاية. بطاقة العادات تستخدم تذكيرات عامة فقط، ولا تتبع بيانات صحية ولا تقدم تشخيصًا أو علاجًا طبيًا.
- لا يوجد ربط تلقائي بحسابات البنوك المصرية أو المحافظ الإلكترونية؛ Actual Budget يعمل على ميزانية تُعدّها أنت وخادم Actual الذي تشغّله.
- لا يوجد حجز طيران/فنادق أو شراء منتجات أو دفع تلقائي.
- لا يوجد تثبيت خدمة خارجية من المتجر بضغطة واحدة؛ البطاقات تجهّز نموذج الإعداد فقط. تحتاج تثبيت الخدمة، ضبط متغيراتها، وتشغيلها بنفسك.
- لا يتم الاتصال عند فتح مركز الإضافات أو حفظ تعريف خادم MCP. يتطلب الاتصال واستخدام الأدوات موافقات VEIO المركزية.
- عميل Streamable HTTP يرسل `MCP-Protocol-Version` الذي تم التفاوض عليه في كل طلب بعد initialize. يعلن VEIO دعم `2025-03-26` حاليًا، ويتحقق من رد الخادم ويرفض أي إصدار غير مدعوم؛ لا نحاول استخدام Shop MCP الذي يتطلب `2026-07-28` حتى تنفيذ ذلك الإصدار واختباره.

## الأصول والتغييرات

- `skills/internal-comms/`: مقتبسة ومكيّفة من Anthropic Agent Skills، Apache-2.0. تم حفظ LICENSE وملفات الإرشاد ومصدر النسخة في UPSTREAM.md.
- `skills/study-guide-tutor/`: مقتبسة ومكيّفة من bassem-elsodany/study-guide-tutor-skill، Apache-2.0. تم حفظ LICENSE وNOTICE ومصدر النسخة في UPSTREAM.md. لم تُنقل سكريبتات المشروع.
- `modules/core/loky_extensions.py`: بطاقات مصادر يومية مع التصنيفات والوصف والترخيص ومتطلبات الربط.
- `modules/ui/veio_extensions_center.py`: بطاقات التواصل والتعلم والتذكيرات والبحث والسفر والتسوق والملفات وGoogle Workspace وGoogle Calendar وGitHub وFirecrawl وOutlook وSupabase المحلي وObsidian وActual وHome Assistant وMealie، مع بطاقات OAuth المقفولة.
- لا تمت إضافة مكتبات تشغيل جديدة للمتطلبات الأساسية، ولا تم حفظ مفاتيح أو حسابات المستخدم.
