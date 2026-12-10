# تكاملات الحياة اليومية في VEIO

## الهدف والنطاق

يجمع هذا الدليل مكونات متجر VEIO التي تساعد في التنظيم اليومي والعمل والتعلم والميزانية والمنزل والملاحظات. المتجر لا يثبت خوادم خارجية تلقائيًا ولا يطلب بيانات حساباتك عند فتحه. قوالب الخوادم المحلية تملأ نموذج MCP فقط؛ يجب أن تثبّت الخدمة وتشغّلها وتراجع العنوان ثم تضغط «إضافة الخادم» بنفسك. الخوادم المستضافة مثل Notion وSlack وTodoist تتصل مباشرة بعد حفظ القالب وإكمال موافقة OAuth. أما Microsoft 365 وSpotify فيحتاجان خادمًا خاصًا تنشره أولًا ثم تدخل عنوانه في VEIO.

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

هذه البطاقات تجهز عناوين وإعدادات اتصال فقط؛ لا تثبت الخدمات ولا تبدأ الاتصال عند فتح المتجر. يجب تشغيل الخادم، وضع السر في متغير بيئة، ومراجعة الصلاحيات. لا تحفظ الرموز أو كلمات المرور داخل `integrations.json`.

| الخدمة | الاستخدام | عنوان MCP في VEIO | متطلبات الربط |
|---|---|---|---|
| Google Workspace | Gmail وDrive وCalendar وTasks وContacts | `http://127.0.0.1:8321/mcp` | خادم `snickery/google-accounts-mcp` غير الرسمي، OAuth Client، Python 3.12+، و`MCP_BEARER_TOKEN`. اربط Docker على loopback فقط. |
| Obsidian | البحث في Vault وقراءة وتحرير الملاحظات | `http://127.0.0.1:3010/mcp` | إضافة Local REST API ومفتاحها، و`MCP_TRANSPORT_TYPE=http` و`MCP_HTTP_PORT=3010`. ابدأ بـ`OBSIDIAN_READ_ONLY=true` وحدد مسارات القراءة. |
| Actual Budget | مراجعة الميزانية والحركات والتصنيفات | `http://127.0.0.1:3600/http` | خادم Actual و`ACTUAL_SERVER_URL` وبيانات الدخول؛ ابدأ بـ`MCP_READ_ONLY=true` واربطه على loopback. |
| Home Assistant | الأجهزة والإضاءة والمناخ والمشاهد | `http://127.0.0.1:47821/` | `HA_URL` و`HA_TOKEN` و`MCP_SECRET`. تعطيل أدوات الأقفال والإنذار المادي مطلوب في البداية. ترخيص المصدر AGPL-3.0. |
| Firecrawl | بحث الويب واستخراج الصفحات | `https://mcp.firecrawl.dev/v2/mcp` | الخطة المجانية keyless توفر search/scrape/parse؛ الأدوات الإضافية تحتاج API key أو OAuth. |
| Outlook الشخصي | البريد والتقويم وجهات الاتصال وTo Do | `http://127.0.0.1:8000/mcp` | `outlook-graph-mcp` عبر pipx، Python 3.10+، Device Code، `read_only=true`، وStreamable HTTP محلي مع Bearer. يدعم Outlook.com/Hotmail/Live الشخصية فقط. |
| Supabase Local | مخطط قواعد البيانات والجداول والسجلات | `http://127.0.0.1:54321/mcp` | Supabase CLI ومشروع محلي. هذه مجموعة أدوات محدودة ولا تستخدمها مع قاعدة إنتاج. |
| Figma Desktop | قراءة سياق التصميمات المفتوحة محليًا | `http://127.0.0.1:3845/mcp` | تطبيق Figma Desktop وDev Mode وEnable desktop MCP server، مع Dev أو Full seat في خطة مؤهلة. لا يدعم كتابة Canvas. |
| Linear Read-only | الفرق والمشاريع والتذاكر والتعليقات | `https://mcp.linear.app/mcp/readonly` | API Key بصلاحية Read فقط، محفوظ في `VEIO_LINEAR_READONLY_TOKEN` ويُرسل كـBearer. |
| Atlassian | Jira وConfluence وJSM وBitbucket وCompass وLoom | `https://mcp.atlassian.com/v2/mcp` | خادم Atlassian الرسمي Apache-2.0؛ OAuth 2.1 أو Personal API Token عبر Basic إذا فعّل مسؤول المؤسسة هذا الخيار. |
| Discord Local | القنوات والرسائل والتفاعل عبر Bot | `http://127.0.0.1:8085/mcp` | خادم SaseQ/discord-mcp المجتمعي MIT، Docker، و`DISCORD_TOKEN` داخل الخادم. لا توجد مصادقة MCP داخلية؛ انشر المنفذ على loopback فقط. |
| Telegram Local (Read-only) | البحث في محادثاتك وقراءة الرسائل والجهات | `http://127.0.0.1:3002/mcp` | `@safra36/telegram-mcp-server`، Node.js 20+، `TG_API_ID` و`TG_API_HASH` وملف جلسة، `TG_MODE=read-only`، وBearer عبر `TG_HTTP_TOKEN`. |
| Notion Hosted | البحث في صفحات Notion وقواعد المعرفة وإدارة المحتوى | `https://mcp.notion.com/mcp` | خادم Notion الرسمي؛ OAuth Authorization Code + PKCE وDynamic Client Registration. لا يحتاج Client ID/Secret يدويًا؛ وافق على مساحة العمل من المتصفح. |
| Slack Hosted (read-only preset) | البحث في الرسائل والقنوات والملفات وقراءة المحادثات والملفات الشخصية | `https://mcp.slack.com/mcp` | Slack App داخلي أو منشور في Marketplace، Client ID/Secret في `VEIO_SLACK_OAUTH_CLIENT_ID` و`VEIO_SLACK_OAUTH_CLIENT_SECRET`، Redirect URL `http://127.0.0.1:8765/oauth/callback`، وفعّل `settings.is_mcp_enabled: true` في App Manifest. القالب لا يطلب صلاحيات كتابة. |
| Todoist Official | المهام والمشروعات والبحث والإكمال والتعديل | `https://ai.todoist.net/mcp` | خادم Todoist الرسمي المستضاف؛ Streamable HTTP وOAuth من المتصفح. لا يحتاج تثبيتًا محليًا أو API token. ابدأ بمشروع تجريبي وراجع موافقة الحساب. |
| Microsoft 365 / OneDrive / To Do | ملفات OneDrive وSharePoint، مهام To Do، البريد والتقويم وجهات الاتصال وOneNote | `https://your-host/mcp` بعد النشر | خادم `sapientsai/microsoft365-mcp-server` (MIT)، Node.js 24+ أو Docker، HTTPS عام، Entra App وOAuth proxy. ابدأ بـ`MS365_PRESETS=personal` و`MS365_READ_ONLY=true`. |
| Spotify | البحث والموسيقى والتشغيل والقوائم والمكتبة | `https://your-host/mcp` بعد النشر | خادم `iceener/spotify-streamable-mcp-server` (MIT)، Cloudflare Worker أو Bun 1.4+ وNode.js 22.18+، Spotify Developer App وOAuth proxy. يتطلب ضبط `MCP_LEGACY_MODE=stateless` للتوافق مع بروتوكول 2025 في VEIO. |
| n8n Instance MCP | استكشاف وإدارة Workflows التي تعرضها صراحة للمساعد | `http://127.0.0.1:5678/mcp-server/http` | خادم MCP مدمج في n8n، يتطلب إصدار 2.18.4+ وتفعيل Instance-level MCP وتوكن API key من شاشة Connect your client. يحفظ في `VEIO_N8N_MCP_TOKEN`. |


**Todoist — todoist/todoist-mcp (MIT)**
- الخدمة الرسمية المستضافة https://ai.todoist.net/mcp تستخدم Streamable HTTP وOAuth. لا تحتاج Node.js أو خادمًا محليًا أو API token عند استخدام الخدمة المستضافة.
- يتيح الخادم قراءة المهام والمشروعات وإنشاء المهام وتعديلها وإكمالها وحذفها. ابدأ بمشروع تجريبي، واستخدم موافقات VEIO لكل استدعاء أداة؛ لا يوجد وضع read-only موثق في الخادم الرسمي.
- راجع صفحة موافقة Todoist والحساب الذي تسجّل دخوله، ويمكن إلغاء ربط VEIO من Settings ثم Integrations داخل Todoist.
- المصدر: https://github.com/todoist/todoist-mcp

**Microsoft 365 / OneDrive / To Do — sapientsai/microsoft365-mcp-server (MIT)**
- اخترنا الخادم الموحد بدل خادم OneDrive منفصل يعمل عبر STDIO؛ هذا المشروع يدعم Streamable HTTP وOAuth proxy لكل مستخدم، ويغطي OneDrive وSharePoint والبريد والتقويم وجهات الاتصال وTo Do وOneNote.
- يتطلب خادمًا تستضيفه بنفسك على HTTPS، وتطبيق Microsoft Entra مع Client ID وClient Secret وTenant ID. إعداد الخادم الموصى به: MS365_AUTH_MODE=oauth-proxy وTRANSPORT_TYPE=httpStream وMS365_TENANT_ID=common وMS365_PRESETS=personal وMS365_READ_ONLY=true. أدخل عنوان https://your-host/mcp في VEIO بعد اكتمال النشر.
- لا تضبط MS365_ORG_MODE=true في البداية؛ فهو يضيف Teams وChats وPlanner ومجالات مؤسسية. ولا ترفع MS365_READ_ONLY إلا بعد مراجعة الأدوات والاسترجاع لكل مجال. خادم Docker يستمع داخل الحاوية على 0.0.0.0؛ اجعله خلف HTTPS reverse proxy ولا تكشفه مباشرة.
- في وضع OAuth proxy يطلب الخادم الأذونات المفوضة باسم المستخدم، ويخزن رموز OAuth مشفرة في مساحة الخادم. اختر مسار تخزين خاصًا ودائمًا بدل /tmp في النشر المستمر.
- المصدر: https://github.com/sapientsai/microsoft365-mcp-server

**Spotify — iceener/spotify-streamable-mcp-server (MIT)**
- الخادم يدعم Streamable HTTP ويستخدم OAuth proxy مع PKCE. يمكن تشغيله على Cloudflare Workers أو Bun؛ Cloudflare يقلل الحمل المحلي على جهاز VEIO.
- يتطلب Spotify Developer App وSPOTIFY_CLIENT_ID وSPOTIFY_CLIENT_SECRET ومفتاح تشفير RS_TOKENS_ENC_KEY. أضف https://your-host/oauth/callback إلى Redirect URIs في Spotify Developer Dashboard، واضبط عنوان /mcp العام.
- يطلب المصدر تسعة نطاقات Spotify كاملة تشمل playlist-modify وuser-modify-playback-state وuser-library-modify؛ لا يوجد وضع قراءة فقط في المصدر الذي تمت مراجعته. لا تنشر الخدمة دون حماية أسرارها وتحديد Origins وHostnames المقبولة. اضبط MCP_LEGACY_MODE=stateless حتى يقبل خادم Spotify عملاء MCP بإصدارات 2025 التي يستخدمها VEIO.
- كل أداة تشغيل أو تعديل تظل خاضعة لموافقة VEIO المركزية؛ استخدم حسابًا تجريبيًا عند أول تجربة.
- المصدر: https://github.com/iceener/spotify-streamable-mcp-server

**n8n — Instance-level MCP الرسمي**
- نستخدم خادم MCP المدمج في n8n على /mcp-server/http بدل تنزيل czlonkowski/n8n-mcp الضخم؛ الخادم المدمج يكفي لمثيل n8n واحد حديث، بينما مشروع المجتمع يضيف ميزات متقدمة وعدة مثيلات لكنه يحتاج موارد واعتمادات إضافية.
- يتطلب n8n 2.18.4+ وحساب Owner أو Admin. افتح Settings ثم Instance-level MCP، فعّل MCP، ثم Connect your client واختر API key. احفظ التوكن في VEIO_N8N_MCP_TOKEN، واتصل بـhttp://127.0.0.1:5678/mcp-server/http أو عنوان HTTPS الخاص بك.
- تفعيل Instance-level MCP لا يعرض كل Workflow تلقائيًا. يجب إظهار كل Workflow صراحة من Access/Available in MCP. ابدأ ببيئة اختبار ولا تعرض Workflows التي تحتوي بيانات اعتماد أو مدفوعات أو تحكمًا في أجهزة حساسة.
- مشروع المجتمع الأقوى للعمليات المتقدمة هو czlonkowski/n8n-mcp (MIT) مع 6,524 اختبارًا معلنًا في README، و3,870 node docs و2,352 template. لكن حجمه كبير؛ لذلك لم نضمّن قاعدة بياناته الضخمة داخل VEIO. يمكن تقييمه لاحقًا كخادم HTTP مستقل عند الحاجة إلى عدة مثيلات أو تحليل أخطاء التنفيذ أو Versioning متقدم.
- المصادر: https://github.com/n8n-io/n8n وhttps://github.com/czlonkowski/n8n-mcp

### ملاحظات الإعداد والأمان

**Google Workspace — `snickery/google-accounts-mcp` (MIT)**
- README يذكر أدوات Gmail وDrive وCalendar وTasks وContacts عبر Streamable HTTP.
- الخدمة قد تستمع على `0.0.0.0` افتراضيًا؛ اربط منفذ Docker بالمضيف على `127.0.0.1` فقط. المشروع غير تابع لـGoogle، ومفاتيح OAuth/Bearer تبقى خارج VEIO.

**Obsidian — `cyanheads/obsidian-mcp-server` (Apache-2.0)**
- يتطلب إضافة Obsidian Local REST API ومفتاحها. ابدأ بـ`OBSIDIAN_READ_ONLY=true`، وحدد `OBSIDIAN_READ_PATHS` و`OBSIDIAN_DENY_PATHS`.
- اترك أوامر Command Palette معطلة لأنها قد تنفذ إجراءات غير محددة الأثر. لا تضع `OBSIDIAN_API_KEY` في `integrations.json`.

**Actual Budget — `agigante80/actual-mcp-server` (MIT)**
- المسار الافتراضي `/http` وليس `/mcp`. اضبط `MCP_BRIDGE_BIND_HOST=127.0.0.1` و`MCP_READ_ONLY=true` في البداية.
- لا تحفظ Sync ID أو كلمات مرور الميزانية أو Bearer token في ملف إعدادات VEIO. لا تفعّل التعديل والحذف إلا بعد مراجعة الأدوات.

**Home Assistant — `driin0/ha-mcp-server` (AGPL-3.0)**
- الخادم واسع الصلاحيات ويتحكم بأجهزة المنزل؛ يستمع على `0.0.0.0` افتراضيًا. احصره على loopback أو جدار حماية، وعطّل `MCP_ENABLE_PHYSICAL_SECURITY` قبل الربط.
- `HA_TOKEN` يخص اتصال الخادم بـHome Assistant، و`MCP_SECRET` يحمي واجهة MCP؛ لا تخلط بينهما.

**Firecrawl — `firecrawl/firecrawl-mcp-server` (MIT)**
- الاتصال المستضاف `https://mcp.firecrawl.dev/v2/mcp`. الخطة المجانية بلا API key توفر search وscrape وparse. لا ترسل صفحات تحتوي بيانات خاصة أو جلسات دخول.
- VEIO لا يدعم OAuth لهذا الخادم حتى الآن؛ المسار keyless هو الذي تم اختياره للبطاقة.

**Outlook — `mpalermiti/outlook-mcp` (MIT، مشروع مجتمع)**
- ثبّت الخدمة منفصلة بـ`pipx install outlook-graph-mcp`، واضبط `tenant_id=consumers` و`read_only=true`، ثم نفذ `outlook-mcp auth`.
- شغّلها مع `OUTLOOK_MCP_TRANSPORT=streamable-http` و`OUTLOOK_MCP_HTTP_HOST=127.0.0.1` و`OUTLOOK_MCP_HTTP_PORT=8000` و`OUTLOOK_MCP_HTTP_TOKEN`. يجب أن يطابق الرمز `VEIO_OUTLOOK_MCP_HTTP_TOKEN`.
- تحذير: `read_only=true` يقيد الأدوات لكنه لا يقلل OAuth scopes التي طلبها التطبيق تلقائيًا. راجع شاشة موافقة Microsoft؛ المشروع مخصص للحسابات الشخصية وليس Microsoft 365 للعمل/الدراسة.

**Supabase — `supabase/mcp` (Apache-2.0)**
- شغّل Supabase CLI محليًا واستخدم `http://127.0.0.1:54321/mcp`. مجموعة أدوات CLI محدودة ولا تستخدم OAuth 2.1.
- لا تربطه بقاعدة إنتاج. ابدأ بمشروع تجريبي وراجع RLS وأقل الصلاحيات قبل السماح بأدوات كتابة.

**Figma Desktop — خادم Figma المحلي**
- افتح ملف Design في تطبيق Figma Desktop، فعّل Dev Mode بـShift+D ثم Enable desktop MCP server. العنوان `http://127.0.0.1:3845/mcp`.
- يتطلب Dev أو Full seat على خطة مؤهلة. خادم Desktop لا يدعم كتابة Canvas أو إرسال UI إلى Figma. الوثائق: https://developers.figma.com/docs/figma-mcp-server/local-server-installation/

**Linear — الخادم الرسمي**
- المسار `/mcp/readonly` لا يعرض أدوات كتابة. أنشئ API Key بصلاحية Read فقط واحفظه في `VEIO_LINEAR_READONLY_TOKEN`؛ يرسله VEIO في ترويسة Bearer.
- لا تستخدم مفتاح Write مع هذا القالب. الوثائق: https://linear.app/docs/mcp

**Atlassian — الخادم الرسمي (`Apache-2.0`)**
- endpoint: `https://mcp.atlassian.com/v2/mcp`. OAuth 2.1 هو المسار الأساسي.
- عند تمكين مسؤول المؤسسة API-token authentication، يمكن استخدام Personal API Token بصيغة Basic. كوّن `email:api_token` إلى Base64 واحفظ Base64 فقط في `VEIO_ATLASSIAN_BASIC_TOKEN`؛ لا تحفظ البريد أو التوكن الخام في `integrations.json`.
- قد يدعم الخادم الإنشاء والتعديل والحذف؛ استخدم أقل scopes وصلاحيات ممكنة. المصدر: https://github.com/atlassian/atlassian-mcp-server

**Discord — `SaseQ/discord-mcp` (مجتمعي، MIT)**
- شغّل Docker مع `-p 127.0.0.1:8085:8085`؛ لا تستخدم `-p 8085:8085` لأنه ينشر المنفذ على واجهات المضيف.
- أنشئ Bot منفصلًا وامنحه أقل أذونات ممكنة، ولا تمنحه Administrator. ضع `DISCORD_TOKEN` في بيئة الحاوية وليس في VEIO.
- الخادم لا يقدم مصادقة HTTP مدمجة لنقطة MCP؛ loopback يقلل الوصول الشبكي لكنه لا يحمي من برامج محلية أخرى. لا تعرضه إلى LAN أو الإنترنت، وراجع أدوات الإدارة والكتابة قبل الموافقة. المصدر: https://github.com/SaseQ/discord-mcp

**Telegram — `safra36/telegram-mcp-server` (مجتمعي، MIT)**
- الحزمة `@safra36/telegram-mcp-server` تتطلب Node.js 20+. أنشئ `api_id` و`api_hash` من https://my.telegram.org/apps، ثم ثبّت الحزمة بـ`npm install -g @safra36/telegram-mcp-server`.
- خزّن `TG_API_ID` و`TG_API_HASH` و`TG_SESSION` في بيئة الخادم، ونفذ `telegram-mcp-server login` مرة واحدة. ملف الجلسة يمنح وصولًا كاملًا للحساب؛ عامله ككلمة مرور ولا ترفعه إلى Git أو سحابة.
- قبل التشغيل اجعل `TG_MODE=read-only` و`TG_HTTP_HOST=127.0.0.1` و`TG_HTTP_PORT=3002` و`TG_HTTP_TOKEN` رمزًا عشوائيًا بطول 16 حرفًا على الأقل. شغّل `telegram-mcp-server start`، وضع الرمز نفسه في `VEIO_TELEGRAM_HTTP_TOKEN`.
- في read-only لا تُسجّل أدوات الكتابة أصلًا. اترك allowlists send/delete/admin فارغة. القراءة نفسها تكشف محتوى محادثاتك للمساعد بعد الموافقة؛ لا تربط الحساب إلا إذا كنت موافقًا على هذا النطاق. المصدر: https://github.com/safra36/telegram-mcp-server

## بطاقات ظاهرة لكنها مقفولة حاليًا

- **Slack MCP** — الخادم الرسمي `https://mcp.slack.com/mcp` أصبح قابلًا للإعداد في VEIO عبر OAuth 2.1 + PKCE وClient ID/Secret، مع موافقة مسؤول مساحة العمل وشرط تفعيل `settings.is_mcp_enabled: true` في App Manifest. يبدأ القالب بصلاحيات قراءة فقط؛ لا تطلب صلاحيات كتابة دون مراجعة منفصلة. مهارات Slack الست تظل منفصلة عن ربط مساحة العمل. https://docs.slack.dev/ai/slack-mcp-server/
- **Trello MCP** — خادم Atlassian الرسمي سحابي ويعتمد OAuth 2.0 consent، ولا يدعم Personal API Tokens لمصادقة MCP. يظل مقفولًا حتى دعم OAuth browser flow وتخزين refresh tokens بشكل آمن. https://github.com/atlassian/trello-mcp-server
- **WhatsApp MCP Stream** — مشروع `loglux/whatsapp-mcp-stream` يستخدم Baileys وStreamable HTTP، لكن README يصرح أن مصادقة MCP المدمجة غير موجودة. رمز رفع الملفات الاختياري لا يحمي نقطة MCP. البطاقة مقفولة حتى مراجعة بوابة مصادقة مستقلة وحماية لوحة الإدارة والوسائط. https://github.com/loglux/whatsapp-mcp-stream
- **Notion** — الخدمة المستضافة `https://mcp.notion.com/mcp` أصبحت قابلة للربط في VEIO عبر OAuth Authorization Code + PKCE وDynamic Client Registration وتجديد الرموز، باستخدام MCP Python SDK الرسمي وتخزين جلسة محمي. راجع مساحة العمل والصلاحيات قبل الموافقة. https://github.com/makenotion/notion-cookbook/blob/main/docs/mcp-client-integration.md
- **Vercel** — الخادم الرسمي `https://mcp.vercel.com` يستخدم OAuth ويقصر الاتصال على عملاء تمت مراجعتهم واعتمادهم. https://vercel.com/docs/agent-resources/vercel-mcp
- **Remote Desktop Commander** — الخدمة المستضافة beta تستخدم OAuth PKCE وتطبيق جهاز مقترنًا، وتمنح المساعد صلاحيات الملفات والطرفية. المستودع العام يحتوي الوثائق والـmanifests فقط، والتنفيذ المستضاف proprietary. https://github.com/desktop-commander/remote-desktop-commander
- **Shop MCP** — خادم Shopify الرسمي `https://mcp.shop.com/` يتطلب MCP protocol `2026-07-28` وOAuth. عميل VEIO الحالي ينفذ `2025-03-26` ويرفض أي إصدار غير مدعوم. لا يوجد Checkout أو دفع في VEIO حاليًا. https://github.com/Shopify/shop
- **TinyFish** — مشروع proxy في prerelease ويتطلب Node.js 22+ ومفتاح API عند الاستخدام المحلي. لم نفعّله قبل ثبات الإصدار ومراجعة سلوك نقل بيانات الويب. https://github.com/tinyfish-io/tinyfish-mcp-server

هذه البطاقات مقفولة عمدًا، وليس بها زر اتصال نشط. لا يتم تجاوز القفل بإدخال URL يدويًا في نموذج MCP.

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
- `modules/ui/veio_extensions_center.py`: متجر الخدمات والمهارات، بما في ذلك Google Workspace/Calendar وGitHub وFirecrawl وOutlook وSupabase وFigma وLinear وAtlassian وSlack Skills وDiscord وTelegram وTodoist وMicrosoft 365 وSpotify وn8n، مع بطاقات OAuth الفعالة لـSlack وNotion وTodoist وبطاقات الخدمات المستضافة التي تحتاج إعدادًا منفصلًا.
- لا تمت إضافة مكتبات تشغيل جديدة للمتطلبات الأساسية، ولا تم حفظ مفاتيح أو حسابات المستخدم.
