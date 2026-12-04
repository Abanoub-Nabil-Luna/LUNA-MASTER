# AI ASSISTANTS LANDSCAPE — الدراسة المقارنة للأنظمة الحقيقية (2026-12-04)

> تاريخ الملاحظة: 2026-12-04. كل الإدخالات الحية مسجَّلة في `SOURCE_REGISTER.md`.
> الأبعاد الـ 16 المطبَّقة: الغرض · الاستدلال · الذاكرة · البحث · الوسائط المتعددة · الصوت · التحكم في الحاسوب/المتصفح · الوكلاء · الأدوات · المهارات · APIs · الموثوقية · الخصوصية/الأمان · الأسعار · القيود · ملاءمة VEIO/ما لا يُنسخ.
> الإفصاح: الملاحظة عبر بحث ويب حي واسترجاع صفحات فقط — **لم يُختبر أي منتج تجاري تشغيليًا**؛ الأرقام التشغيلية الدقيقة (زمن استجابة فعلي، جودة يومية) تبقى `NEEDS INVESTIGATION`.

---

## 1. ChatGPT / OpenAI

**آخر حالة مُوثَّقة (رسمية، مؤرَّخة):** Operator (معاينة بحثية) دُمج بالكامل في ChatGPT كـ **ChatGPT agent** في 17 يوليو 2025؛ متاح على Pro/Plus/Team ثم Enterprise/Edu. نموذج الأساس CUA (Computer-Using Agent) ضمن عائلة o3. حالة نوفمبر 2026: GPT-6.2 "Astra and Sol" (17 Nov 2026)، GPT-6.1 "Terra" (استدلال بصري + computer use دقيق)، GPT-Realtime-2 (نموذج صوت بـ reasoning قابل للضبط)، GPT-Realtime-Translate، GPT-Realtime-Whisper. Assistants API أُعلن إيقافه لصالح Responses API. Agent Builder أُعلن إهماله. Agents SDK + Agents API (بـ scheduled automations في public beta).

| البُعد | الحالة الملاحظة | الثقة |
|---|---|---|
| الاستدلال | نماذج reasoning موحَّدة مع أدوات داخل مسار واحد (agent mode) | OFFICIAL — DATED |
| الذاكرة | ذاكرة محادثة/مستخدم في التطبيق؛ سلوكها عبر الـ API مختلف | OFFICIAL |
| البحث | بحث ويب مدمج + deep research مدموج في الـ agent | OFFICIAL |
| وسائط متعددة | صور/صوت/فيديو عبر التطبيق و API (Realtime يدعم image inputs) | OFFICIAL |
| صوت | Realtime API أصبح GA (speech-to-speech، barge-in، أدوات أثناء المحادثة، SIP للمكالمات، remote MCP) | OFFICIAL — DATED |
| تحكم حاسوب | متصفح افتراضي مُدار داخل بيئة OpenAI (ليس حاسوب المستخدم)؛ CUA عبر computer-use-preview في الـ API | OFFICIAL |
| وكلاء | ChatGPT agent (مهام متعددة الخطوات داخل بيئتهم)، Agents SDK مفتوح المصدر | OFFICIAL |
| أدوات/مهارات | أدوات داخلية + MCP (client + remote MCP servers) | OFFICIAL |
| أمان | System card موثّق: تصعيد تسجيل دخول، حماية من prompt injection، عزل بيئة، تحذير صريح من مخاطر الربط بحسابات حساسة | OFFICIAL |
| أسعار | اشتراكات تطبيق؛ API بالتوكن — **التحقق قبل أي قرار بناء** | VERIFY |

**ملاءمة VEIO:** نمط "متصفح افتراضي معزول" أفضل من تحكم مباشر بحاسوب المستخدم (أقل خطورة)؛ system card المرجع لشفافية الأمان. **لا يُنسخ:** الاعتماد على منتج مُدار مغلق كأساس، وعدم الافتراض أن قدرات التطبيق متاحة عبر API (إهمال Assistants API درس واقعي).

## 2. Claude / Anthropic

**آخر حالة مُوثَّقة:** جيل نماذج 5.x (Opus 5.5 الافتراضي، Sonnet 5.5، Haiku 5.5)؛ Opus 4.5 أُهمل على منصات Anthropic. **Computer Use** عبر مجموعة أدوات عميلة `computer_toolset_20260801` (17 أداة: screenshot, left_click, type, zoom…) تُنفَّذ في بيئة المطوّر نفسها، مع مصنِّفات آلية للكشف عن prompt injection على مخرجات الأدوات (بما فيها لقطات الشاشة). **Agent Skills**: معيار مفتوح (19 مهارة مفتوحة المصدر) تبرَّع به Anthropic إلى Agentic AI Foundation — إشراف AAIF منذ 22 Oct 2026. **MCP**: معيار مفتوح منذ Nov 2024، تبرَّع به إلى Linux Foundation Dec 2025، تبنّته OpenAI وGoogle DeepMind وMicrosoft بحلول Mar 2026. **Cowork**: مساحة عمل كلود (معاينة Jan 2026 → GA Apr 2026 → ويب/هاتف Jul 2026)؛ مهام سحابية في بيئة معزولة، حفظ جلسات على الحساب، تصعيد تلقائي إلى سؤال المستخدم عند التعثر، ومصنِّف يراجع أفعال المتصفح/الحاسوب (مع احتمال الاحتفاظ بنسخة من آخر لقطة شاشة). **Claude in Chrome** يعمل على الصفحات المفتوحة بجلسة المستخدم — مقابل متصفح Cowork المدمج (Sep 2026) في بيئة نظيفة معزولة. **Claude Duet**: وكيل شخصي استباقي (معاينة بحثية بقائمة انتظار، 21 Oct 2026، Pro/Max بالولايات المتحدة). **Claude Code + Agent SDK**: subagents وhooks وMCP؛ قيود ترخيص موثقة (لا استخدام claude.ai login لأطراف ثالثة).

| البُعد | الحالة الملاحظة | الثقة |
|---|---|---|
| تحكم حاسوب | الأنضج تجاريًا: أدوات عميلة + مصنِّفات أمان + توثيق رسمي | OFFICIAL — DATED |
| وكلاء | Managed Agents + Cowork + Duet (استباقي) + Agent SDK | OFFICIAL |
| مهارات | Agent Skills كمستندات معيارية مفتوحة تحت حوكمة AAIF | OFFICIAL |
| أمان | تدريب ضد prompt injection + مصنِّفات + تحكم مؤسسي + توثيق ثغرة cross-extension (May 2026) وتحصينات لاحقة | OFFICIAL — DATED |

**ملاءمة VEIO:** الأقرب عالميًا لما تبنتَه LUNA فعليًا (بوابة مركزية + تأكيد مستخدم + تصعيد عند التعثر). المهارات كملفات معيارية نمط مجدي لـ VEIO. **لا يُنسخ:** skills من مصادر غير موثوقة (تحذير Anthropic الصريح)، واستباقية Duet-style بدون بوابة صلاحيات واضحة.

## 3. Gemini / Google

**آخر حالة مُوثَّقة:** عائلة Gemini 3.x → 3.8؛ **Live API** (`gemini-3.1-flash-live-preview` منذ 26 Mar 2026، ثم Gemini 3.8 Live GA صوت↔صوت). **Computer Use**: معاينة (7 Oct 2025) ثم أداة ضمن Gemini وGemini 3 Flash (29 Jan 2026). **Deep Research** كوكلاء API رسميين (`deep-research-preview-04-2026` و`deep-research-max-preview-04-2026`) مع تخطيط تعاوني، MCP server integration، File Search، تقارير مُستشهدة؛ ووكيل Enterprise على Vertex (توثيق 2026-12-01). **Jules**: وكيل برمجة غير متزامن. **Project Astra**: نموذج بحثي (spatial processing, screensharing, tool use؛ تغطية ICML 2026 تشير لهدف <300ms) يغذّي Gemini Live وليس منتجًا مستقلًا. `gemini-embedding-2` GA. TTS: **Gemini 3.8 Flash TTS** (أُعلن 23 Sep 2026) يشمل **العامية المصرية (ar-EG)** مع MSA — إدخال حاسم لعرب VEIO.

| البُعد | الحالة الملاحظة | الثقة |
|---|---|---|
| صوت | Live API (صوت↔صوت) + TTS بعربية مصرية مسمَّاة رسميًا | OFFICIAL — DATED |
| بحث | Deep Research كوكيل API غير متزامن (interactions API) | OFFICIAL |
| وسائط | نماذج natively multimodal؛ توليد صور (Nano Banana 2.1 GA) وفيديو | OFFICIAL |
| أمان | "Gemini Agent" مقيد جغرافيًا/لغويًا (US, English-only) — قيد معلن | OFFICIAL |

**ملاءمة VEIO:** مرشّح لمزوّد الصوت العربي (TTS بعامية مصرية موثّق رسميًا) + embedders (LUNA تستخدم Gemini embeddings بالفعل). **لا يُنسخ:** الاعتماد على نماذج معاينة قابلة للإطفاء (Live API نماذج تُطفأ دوريًا — موثّق في changelog)، وقيود Agent الجغرافية.

## 4. Grok / xAI

**آخر حالة مُوثَّقة:** Grok 4.7 (21 Sep 2026) النموذج الرئيسي (agentic tool calling، reasoning قابل للضبط، معرفة حتى May 2026)؛ Grok 4.20 Multi-Agent (فبراير 2026، وكلاء متعددون للبحث العميق)؛ Voice API مع alias `grok-voice-latest`؛ Grok Build (معلن، قائمة انتظار). Grok 5 "قيد الطريق" — **غير موثّق رسميًا: ANNOUNCED/RUMORED**.

| البُعد | الحالة الملاحظة | الثقة |
|---|---|---|
| استدلال | reasoning قابل للضبط + وكلاء متعددون للبحث العميق (4.20) | OFFICIAL — DATED |
| أدوات | code_interpreter، file_search، web/X search، MCP — عبر Responses API | OFFICIAL |
| أسعار | تقارير مستقلة متضاربة جزئيًا — **اختلاف موثَّق؛ التحقق من docs.grok.com** | DISAGREEMENT DOCUMENTED |

**ملاءمة VEIO:** خيار نموذج اقتصادي للبحوث المتوازية. **لا يُنسخ:** الربط بنظام X كأساس للمساعد الشخصي، ولا استقرار الترقيم (4.20 قبل 4.7).

## 5. Perplexity

**آخر حالة مُوثَّقة:** **Comet** متصفح agentic متاح عالميًا (iOS Mar 2026، ثم Android/Windows/Mac) + تكامل في Samsung Internet؛ **Comet Assistant** يعمل عبر تعدد التبويبات مع شفافية أفعال كاملة (يرى المستخدم مكان النقر والتمرير، وreasoning خطوة-بخطوة في sidecar)؛ تحكم مؤسسي عبر MDM وسياسات متصفح. **Deep Research API (Sonar)** قابلة للبرمجة. **Computer** (Mar 2026). **DRACO benchmark** (Feb 2026) بُني بواسطة Perplexity نفسها — **تعارض مصالح معلن؛ النتيجة تُعامَل كادعاء قابل للاختبار**. قضية Amazon ضد Comet (أمر مبدئي Mar 2026 ألغاه Ninth Circuit في 4 Aug 2026 وأُعيدت للدائرة الابتدائية).

**ملاءمة VEIO:** أفضل نمط مرجعي لـ **شفافية أفعال الوكيل** — مبدأ مطابق لفلسفة LUNA (preview قبل الإعادة، سجلات تدقيق). **لا يُنسخ:** benchmark ذاتي التسويق، ووعود "Computer" دون تحقق.

## 6. Microsoft Copilot (ويندوز)

**آخر حالة مُوثَّقة (رسمية + تغطية موثّقة):** 2025–2026 تحوّل ويندوز نحو "agentic OS": **Copilot Actions** (وكيل ينفّذ مهام متعددة الخطوات داخل **Agent Workspace** معزولة؛ معاينة تجريبية opt-in؛ مراقبة/إيقاف/سجل أفعال؛ توقيع الوكلاء + إبطال بشهادات + حجب AV-مدعوم)، **Copilot Vision** (وعي شاشة بإذن)، **Copilot Voice** ("Hey Copilot")، **Ask Copilot**، **Click to Do** (Copilot+ hardware)، **Agent Runtime + MCP أصلي في ويندوز** (Build 2026) و**Windows AI Foundry** (NPU). عام 2026 أيضًا تراجع جزئي: إزالة Copilot من Notepad/Photos/Snipping Tool/Widgets (تغطية May 2026). **Recall** يظل أعنف أمثلة رد الفعل الخصوصي.

**ملاءمة VEIO:** VEIO مساعد سطح مكتب ويندوز — **MCP أصلي في ويندوز** يعني أن مهارات VEIO يمكن أن تُبنى كسيرفرات MCP تظهر في ويندوز مباشرة. درس Actions الحاسم: عزل مساحة العمل + توقيع + سجلات = نفس أهداف بوابة LUNA. **لا يُنسخ:** الانتشار في كل زاوية UI (تراجعت Microsoft عنه بنفسها)، وVision دائم التشغيل.

## 7. Meta AI

**آخر حالة مُوثَّقة:** أُعيد بناؤه على **Muse Spark** (8 Apr 2026، أول نموذج مغلق خارج خط Llama) بعد Llama 4 (Scout/Maverick)؛ Llama 4 Behemoth مُجمّد (تقارير ثالثة). توزيع هائل (WhatsApp/Instagram/Facebook/Messenger + تطبيق مستقل + Ray-Ban Meta)؛ صوت full-duplex؛ ذاكرة اختيارية؛ صور (Imagine). اختبار اشتراكات Meta One (تقارير، ~$7.99/$19.99 — **غير رسمي: VERIFY**). لا سطح API وكلاء للمساعد نفسه (MCP/A2A غير متاح)؛ المطوّرون يستخدمون Llama كأوزان مفتوحة.

**ملاءمة VEIO:** درس التوزيع + درس "المجانية مقابل الخصوصية". **لا يُنسخ:** نموذج الخصوصية الإعلاني، ولا افتراض استمرار Llama كمسار استهلاكي (Meta نفسها خرجت عنه).

## 8. DeepSeek

**آخر حالة مُوثَّقة (رسمية):** عائلة **V4** (معاينة 24 Apr 2026 → V4-Pro GA 13 Aug 2026 → V4.1-Flash 10 Sep 2026 وتحديث 17 Oct 2026 بمدخل صور أصلي) — سياق 1M، ترخيص **MIT**، thinking modes (Non-think/Think High/Think Max)، tool calls + JSON + Responses API + نقطة توافق Anthropic؛ تسعير peak/off-peak. **R2 غير موجود رسميًا** (فُحصت القنوات الرسمية — كل ادعاء R2 شائعة). إهمال deepseek-chat/deepseek-reasoner بعد 24 Jul 2026.

**ملاءمة VEIO:** أفضل خيار مفتوح الوزن منخفض الكلفة (MIT بلا قيود) + تفكير مدمج في API واحد. **لا يُنسخ:** مخاطر خصوصية/امتثال الاستضافة (تقييم مطلوب)، وتذبذب أسماء النماذج (درس: تجريد أسماء النماذج).

## 9. أدوات البرمجة (Cursor · GitHub Copilot · Claude Code)

- **Cursor** (Anysphere): Cursor 2.0/3.0 (2 Apr 2026) — **Agents Window** لتشغيل وكلاء متوازيين (worktrees محلية/سحابية/SSH)؛ Cloud Agents؛ Browser for Agent GA؛ **sandboxed terminals** افتراضيًا على macOS؛ **Voice chat مع الوكيل في مكالمة realtime**؛ فحوصات أمان أسرار عند النشر. JetBrains عبر Agent Client Protocol (Mar 2026).
- **GitHub Copilot**: Agent Mode GA؛ **Coding Agent** سحابي على GitHub Actions يفتح draft PR — **لا يستطيع دمج/اعتماد نفسه (قاعدة إلزامية موثقة)**؛ **Copilot CLI** GA (25 Feb 2026)؛ **Agent Plugins 1.0** (AWS+Anysphere+Microsoft+OpenAI+Vercel، 6 Aug 2026؛ انضم Google) — GA في VS Code/Copilot CLI/SDK (12 Aug 2026)؛ MCP؛ Metrics GA.
- **Claude Code**: terminal/IDE/desktop/browser؛ subagents وhooks وMCP وAgent SDK.
- **OpenAI:** Codex CLI + Codex agent سحابي (بيئة معزولة لكل مهمة)؛ **Google:** Jules (غير متزامن) + Gemini CLI.

**الدرس المهيمن:** انتقال الصناعة كلها من "إكمال تلقائي" إلى **وكلاء بحدود صريحة**: sandbox افتراضي، مراجعة إنسانية إجبارية قبل الدمج، فحوصات أسرار قبل النشر، سجلات أفعال. قابلة للنقل مباشرة إلى VEIO.

## 10. الصوت والمساعدات الشخصية

- **Alexa+**: GA أمريكا Feb–Apr 2026 ($19.99 أو مجاني مع Prime)، LLM + تكاملات (Uber/Ticketmaster/OpenTable)؛ ضعف مستقل: عدم استقرار، تجربة تطبيق متأخرة، **كل الأوامر سحابية** (أُزيل الخيار المحلي الأخير).
- **Gemini for Home / Gemini Live**: بديل Google Assistant (نشر مبكر للمنزل؛ Live على Pixel/نماذج Nest محددة)؛ الأقوى لغويًا في تغطيات مستقلة (~92% أسئلة معقدة مقابل 78% Siri/75% Alexa — منهجية غير منشورة بالكامل: `NEEDS INVESTIGATION`).
- **Siri / Apple Intelligence**: Siri AI (WWDC 2026) إعادة بناء كاملة، **نماذج أساس مشتركة مع Google Gemini** (تبعية معلنة) + handoff إلى ChatGPT؛ on-device + Private Cloud Compute؛ **متأخرة**: beta iOS 27 (14 Sep 2026)، إطلاق كامل خريفي 2026، غير متاحة بالـ EU.

**الدروس:** الاستباقية بلا إذن ترفضها السوق؛ "وعي السياق الشخصي" أصبح معيارًا؛ الخصوصية الفعلية (on-device) ميزة تنافسية لا عائقًا.

## 11. منصات الوكلاء (قائمة موسَّعة)

| النظام | جوهر النموذج | درس VEIO |
|---|---|---|
| ChatGPT agent (OpenAI) | متصفح افتراضي معزول + تنفيذ متزامن/غير متزامن | عزل بيئة التنفيذ |
| Claude Cowork (Anthropic) | مهام سحابية معزولة + تصعيد للمستخدم عند التعثر + مصنِّفات أفعال | تدرج في الثقة |
| Gemini Computer Use | أداة CU داخل Gemini 3 Flash عبر رؤية الشاشة | تصعيد تدريجي من أداة إلى وكيل |
| Copilot Actions (Microsoft) | Agent Workspace معزولة + توقيع وكيل + إبطال شهادات | حوكمة وكلاء على مستوى OS |
| Comet (Perplexity) | متصفح agentic بشفافية أفعال كاملة | الشفافية كواجهة أساسية |
| Manus | وكيل عام سحابي بخط تنفيذ مرئي | خطوات مرئية تبني الثقة |
| Devin (Cognition) | "مهندس AI" سحابي؛ فجوة عرض/واقع موثقة تاريخيًا | لا وعد يتجاوز القياس الصادق |
| LangGraph | رسم حالة دائم + نقاط تحقق + human-in-the-loop | الأنضج لإنتاج Python |
| CrewAI | فرق أدوار + ذاكرة دلالية مدمجة؛ توكن أعلى 40–50% | تعدد الوكلاء له ثمن فعلي |
| AutoGen / MS Agent Framework | محادثات متعددة الوكلاء | خطر حلقات نقد لانهائية (موثّق) |
| OpenAI Agents SDK | handoff-based orchestration | نمط بسيط للتكليف بين الوكلاء |
| Claude Agent SDK | subagents + hooks + MCP؛ قيود ترخيص تجارية | قراءة الترخيص قبل البناء |

**النتيجة المركزية:** تكلفة الأنظمة متعددة الوكلاء موثقة (توكن أعلى، حلقات نقد، فشل انتشار) — VEIO يبدأ بوكلاء فرديين محدودين بأدوات جيدة، وتعدد الوكلاء فقط حيث يثبت جدواه (بحث متوازٍ، توليد متعدد الحلول — ما يفعله ThinkingEngine في LUNA محليًا).

## 12. جدول المقارنة الأفقي

| القدرة | ChatGPT | Claude | Gemini | Grok | Perplexity | Copilot | Meta AI | DeepSeek |
|---|---|---|---|---|---|---|---|---|
| وكيل تنفيذي | ✅ GA | ✅ GA (Cowork) | ◐ preview/partial | ◐ بحث متعدد وكلاء | ✅ متصفح | ✅ experimental | ❌ | ❌ (API فقط) |
| تحكم حاسوب/متصفح | متصفح افتراضي | أدوات CU + متصفحان | CU أداة | ❌ (غير مُثبت) | متصفح كامل | Agent Workspace | ❌ | ❌ |
| صوت زمني حقيقي | ✅ GA (Realtime-2) | ◐ | ✅ GA (Live 3.8) | ✅ Voice API | ◐ Voice Mode | ✅ (Hey Copilot) | ✅ | ❌ |
| عربية مصرية | جزئي | جزئي | **TTS ar-EG رسمي** | غير موثّق | غير مُثبت | غير مُثبت | جزئي | غير مُثبت |
| مهارات/أدوات مفتوحة | MCP | **Skills + MCP (معايير مفتوحة)** | MCP (Deep Research) | MCP | محدود | **MCP أصلي في ويندوز** | ❌ | tool calls فقط |
| نموذج مفتوح الوزن | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | Llama | **✅ MIT** |

✅ إنتاج مُتحقَّق · ◐ معاينة/محدود · ❌ غير متاح أو غير مُوثَّق — الحالة عند 2026-12-04.
