# مكتبة الشيفرات الخارجية — third_party

هذا المجلد يحوي نسخًا مرجعية ومقتطفات من مشروعات خارجية. **ليس مجلدًا لتحميل وحدات التشغيل منه مباشرة**. كل نسخة تحتفظ بترخيصها وبيانات مصدرها قدر الإمكان.

| المجلد | المصدر | الترخيص | نطاق النسخة | حالة LUNA |
|---|---|---|---|---|
| `browser-use/` | [browser-use/browser-use](https://github.com/browser-use/browser-use) | MIT | 148 ملفًا من upstream مع LICENSE وUPSTREAM وLUNA_IMPORT_NOTES | أنماط الوصول الدلالي وحماية التصفح مكيّفة في متصفح LUNA؛ الـREPL وagent loop الأصليان غير مشغّلين |
| `openeidon/` | [Yelt-sk/OpenEidon](https://github.com/Yelt-sk/OpenEidon) | Apache-2.0 | 1,650 ملفًا مطابقًا من 1,676: 777 مصدرًا و519 اختبارًا وملفات Rust ووثائق وأمثلة، مع LICENSE وNOTICE وIMPORT_NOTES | مرجع فقط؛ تكيّفت أفكار محددة داخل وحدات LUNA مستقلة، ولا تُشغّل الحزمة الأصلية |
| `lobsterai/` | [netease-youdao/LobsterAI](https://github.com/netease-youdao/LobsterAI) | MIT (with separately licensed subpackages noted in-place) | 480 selected files matching upstream Git blob hashes from 4,322, covering agent/browser/computer, command and skill security, Office OOXML, Desktop Companion, Skill Creator, IMAP/SMTP email, and tests | Reference only; selected Electron/TypeScript/Node/Python scripts are not activated in LUNA runtime; adapt through Python/PySide and LUNA approval/privacy gates |
| `ufo-reference/` | [microsoft/UFO](https://github.com/microsoft/UFO) | MIT | 11 pinned Windows/Office automation source files + LICENSE + SHA-1 manifest | Reference only; adapt selected UIA, grounding and COM patterns through VEIO's central permissions |
| `windows-mcp-reference/` | [CursorTouch/Windows-MCP](https://github.com/CursorTouch/Windows-MCP) | MIT | 10 pinned desktop/tree/UIA source files + LICENSE + upstream pyproject + SHA-1 manifest | Reference only; upstream requires Python 3.14+ and has unrestricted OS-control surface; no runtime dependency |
| `stagehand-reference/` | [browserbase/stagehand](https://github.com/browserbase/stagehand) | MIT | Selected SDK/browser-batch/controller source + LICENSE + manifest | Reference only; adapt observe-act-verify patterns to VEIO's Playwright agent; no Browserbase runtime required |
| `crawl4ai-reference/` | [unclecode/crawl4ai](https://github.com/unclecode/crawl4ai) | Apache-2.0 | Selected crawler config/extraction source + docs + LICENSE + manifest | Reference only; use bounded parsing/extraction ideas in VEIO's existing browser adapter; no second browser runtime |
| `openadapt-reference/` | [OpenAdaptAI/OpenAdapt](https://github.com/OpenAdaptAI/OpenAdapt) | MIT | Selected Flow API/compile-agent source + LICENSE + manifest | Reference only; adapt recording/replay verification patterns into VEIO sessions; never bypass VEIO approvals |
| `QwenCleo-ASR/` | [MohammedAly22/QwenCleo-ASR](https://github.com/MohammedAly22/QwenCleo-ASR) | Apache-2.0 | inference wrapper وnormalization وstreaming وCLI وModel Card | مزود ASR اختياري صريح `LOKY_ASR_BACKEND=qwencleo` (ويدعم `LOKY_ASR_PROVIDER=qwencleo` للتوافق مع الإعداد القديم)؛ checkpoint محلي فقط، والافتراضي لا يتغير |
| `VoiceTuT-TTS/` | [MohammedAly22/VoiceTuT-TTS](https://github.com/MohammedAly22/VoiceTuT-TTS) | Apache-2.0 | inference وnormalization عربية وسجل متحدثين وCLI | مزود TTS اختياري صريح `LOKY_TTS_BACKEND=voicetut`؛ checkpoint محلي و`references.json` |
| `markitdown/` | [microsoft/markitdown](https://github.com/microsoft/markitdown) | MIT | Snapshot مثبت على commit `06dd724d5ea980f03a25de87a02f5d25c68addd3`: 202 من 203 ملفات upstream؛ يشمل core وOCR وMCP وsample-plugin والاختبارات والـfixtures | مرجع مصدر فقط؛ تكامل LUNA عبر حزمة PyPI وadapter مستقل، ولا يتم استيراد كود هذا المجلد إلى runtime |
| `mcp-python-sdk/` | [modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk) — MIT | 57 ملفًا مطابقًا من client/session APIs وstdio/Streamable HTTP وmcp-types وcaching/subscriptions وOAuth/client credentials وعمليات Windows/POSIX واختبارات العميل والنقل والمصادقة | مرجع فقط؛ نسخة SDK v2 جزئية وتحتاج `mcp-types` واعتماديات إضافية. تُستخدم لتكييف stdio وOAuth مستقبلًا مع بوابة LUNA المركزية |
| `nemo-fabric/` | [NVIDIA/NeMo-Fabric](https://github.com/NVIDIA/NeMo-Fabric) — Apache-2.0 | 14 ملفًا مختارًا من Adapter contract ودورات start/invoke/stop واختبارات المطابقة، مع أمثلة Hermes وOpenHands وmini-SWE | مرجع فقط؛ المشروع الكامل يعتمد على Rust core وSDK/منصة متعددة الحزم. نستخدم العقد والأمثلة لبناء VEIO-owned adapter ولا ندمج Fabric runtime |
| `inspect-ai/` | [UKGovernmentBEIS/inspect_ai](https://github.com/UKGovernmentBEIS/inspect_ai) — MIT | 55 ملفًا upstream + 3 ملفات provenance محلية؛ scorer/metrics/model-grading/approval وأدلة المقاييس والـsolvers واختبارات scorer والموافقة البشرية | مرجع فقط؛ لا اعتماد Inspect أو استيراد إلى runtime؛ التكييف المستقبلي يجب أن يستخدم ToolAgent الحالي وقيوده |
| `a2a-python/` | [a2aproject/a2a-python](https://github.com/a2aproject/a2a-python) — Apache-2.0 | 30 ملفًا upstream + 3 ملفات provenance محلية؛ Agent Card وJSON-RPC وJWS/JCS canonicalization vectors/signing example/version tests | مرجع فقط؛ عميل VEIO الحالي لا يزال يرفض البطاقات الموقعة حتى بناء verifier واختباره |

## بروتوكول A2A

- تمت مراجعة مواصفة [A2A v1.0.1](https://a2a-protocol.org/v1.0.1/specification/) وبُني adapter أصلي محدود في `modules/core/luna_integrations.py`، ولا يستخدم عميل OpenEidon القديم المبني على A2A 0.1.
- يدعم JSON-RPC 2.0 / `A2A-Version: 1.0`، Agent Card عبر `/.well-known/agent-card.json`، `SendMessage` النصي و`GetTask`.
- لا يدعم streaming أو رفع/تنزيل ملفات أو OAuth/OIDC أو mTLS أو تشغيل A2A server. يدعم فقط HTTP Bearer/Basic في Authorization وAPI-key في header بعد مطابقته مع securityRequirements؛ ويجب ضبط key_header وkey_prefix وفق بطاقة الوكيل (استخدم key_prefix فارغًا مع API-key header). يرفض بطاقات JWS الموقعة حتى يتوفر verifier، ويرفض endpoint من origin مختلف والتحويلات وواجهات غير JSONRPC 1.0.
- فحص DNS والعناوين الخاصة لا يحدث أثناء تحميل integrations.json أو إنشاء العميل؛ يُنفذ بعد استهلاك الموافقة المركزية مباشرة قبل كل HTTP request. يظل هذا فحص SSRF قبل الاتصال وليس pinning لنتيجة DNS.
- كل اكتشاف أو إرسال أو استرجاع Task يتطلب موافقة `network` لمرة واحدة ومربوطة بالعملية؛ لا يحدث اتصال عند استيراد ملف الإعداد.
- بيانات Agent Card والرسائل ونتائج المهام الخارجة من الوكيل تُعرض بعلامة صريحة أنها بيانات بعيدة غير موثوقة وليست تعليمات للنظام.
- الإعداد يتم يدويًا في `integrations.json` تحت مصفوفة `agents`؛ وجود adapter لا يعني تسجيل وكيل خارجي تلقائيًا.

## حزم المهارات (Hermes — MIT)

- تم تكييف فكرة Skill Bundles من `NousResearch/hermes-agent` (MIT؛ المرجع الأصلي محفوظ تحت `docs/research/imported/hermes-agent/`) في محمّل LUNA الأصلي `modules/core/loky_skills.py`.
- ملفات YAML في `skill-bundles/` أو مجلد المستخدم المجاور لـ`skills/` تجمع حتى 12 مهارة مثبتة تحت أداة `use_skill_bundle`.
- يتم التحقق من YAML عبر `safe_load`، ورفض الحقول غير المدعومة والروابط الرمزية والأعضاء غير المثبتة والملفات الكبيرة. تتغير ذاكرة التخزين المؤقت ببصمة المحتوى، لا بتاريخ التعديل فقط.
- تحميل الحزمة يعيد تحميل كل مهارة عبر مسار LUNA الحالي، بما فيه فحص أمان كل مهارة. النص الناتج يبقى توجيهًا غير موثوق ولا يضيف أدوات أو صلاحيات ولا يشغّل السكربتات.
- التعريفات المبدئية: `document-suite` و`research-and-audit`. يمكن للمستخدم إنشاء ملفات YAML إضافية دون تعديل الكود.

## تكاملات تشغيلية اختيارية

هذه الوحدات ليست مجرد مراجع، لكنها لا تعمل افتراضيًا ولا تنزّل أوزانًا تلقائيًا:

- **QwenCleo-ASR**: يمر عبر `modules/core/loky_speech.py` عندما تضبط `LOKY_ASR_BACKEND=qwencleo` (ويدعم `LOKY_ASR_PROVIDER=qwencleo` للتوافق مع الإعداد القديم) وتحدد `LOKY_QWENCLEO_MODEL_PATH` إلى checkpoint محلي موجود. لا ينزّل أوزانًا ولا يرجع خفيةً إلى Whisper عند الفشل؛ الافتراضي يبقى Gemini ثم Whisper المحلي. ملف التثبيت الاختياري `requirements-qwencleo.txt`.
- **VoiceTuT-TTS**: يمر عبر `TTSWorker` عندما تضبط `LOKY_TTS_BACKEND=voicetut` وتحدد `LOKY_VOICETUT_MODEL_PATH` إلى مجلد checkpoint محلي يحتوي `reference_speakers/references.json`. لا ينزّل أوزانًا تلقائيًا؛ الافتراضي يبقى Edge TTS. ملف التثبيت الاختياري `requirements-voicetut.txt`.
- **RealtimeSTT**: تكامل LUNA الاختياري موجود في `modules/core/loky_speech.py` ويُثبت من `requirements-realtimestt.txt`. يتطلب `LOKY_ASR_BACKEND=realtimestt` ومجلد Faster-Whisper محليًا في `LOKY_REALTIME_STT_MODEL_PATH`؛ يمتلك الميكروفون وحده أثناء التشغيل.
- **openWakeWord**: تكامل اختياري في `modules/core/lok_wake_word.py` وحزمة `openwakeword` في `requirements-optional.txt`. يحتاج ملف نموذج محليًا مخصصًا في `LOKY_OPENWAKEWORD_MODEL_PATH`؛ لا يوجد نموذج عربي للونا مضمّن.
- **MarkItDown**: يستخدم `DocumentReader` حزمة MarkItDown الاختيارية للامتدادات المحلية المسموح بها فقط، مع `enable_plugins=False` وحدود حجم/نص. لا تُفعّل تحويلات URL أو ZIP أو خدمات وصف الصور/تفريغ الصوت.
- **Browser Use**: أنماط الوصول الدلالي والحدود الشبكية مكيّفة داخل `modules/core/loky_browser_agent.py`. المصدر الخارجي لا يُشغّل، ولا تُستخدم REPL أو أداة CDP خام.


تُرفض معرّفات Hugging Face البعيدة لهذه المحركات؛ يجب توفير مجلدات الأوزان محليًا أولًا. اختبار Windows الفعلي واختبار صوت حقيقي يظلان مطلوبين قبل اعتبار جودة المحركات الجديدة معتمدة على جهاز المستخدم.

## مواصفة Agent Skills الرسمية

- حُفظت وثائق المواصفة الرسمية ودليل البداية وأفضل الممارسات وتقييم جودة المهارات وإرشادات السكربتات داخل `docs/research/imported/agent-skills-spec/`.
- المصدر: [agentskills/agentskills](https://github.com/agentskills/agentskills)، مثبت على commit `83021e2be457a9b6679148719c1f6074f0ad975e`.
- الوثائق مرخصة CC-BY-4.0، وملف الترخيص الأصلي محفوظ بجوارها. هذا مرجع للمواصفة فقط؛ `modules/core/loky_skills.py` يظل محمّل VEIO المملوك للمشروع، ولا يتم تشغيل سكربتات المهارات تلقائيًا.

## قواعد مهمة

1. اقرأ `UPSTREAM.md` أو `IMPORT_NOTES.md` أو `LUNA_IMPORT_NOTES.md` في كل مشروع قبل استخدام أي ملف.
2. لا تضف اعتماديات upstream إلى `requirements.txt` لمجرد وجود نسخة مصدرية هنا. الاعتماديات الاختيارية يجب أن تُوثق وتُختبر منفصلة.
3. لا تُشغّل أي كود من هذا المجلد في LUNA دون تكامل صريح واختبارات وبوابة أمان. الاستثناءات التشغيلية الاختيارية الحالية: QwenCleo وVoiceTuT عبر مسارات checkpoints محلية، وMarkItDown عبر حزمة PyPI مع تعطيل plugins. أما Browser Use فالمكيّف التشغيلي هو كود LUNA الأصلي؛ ملفات upstream نفسها لا تُستورد إلى runtime.
4. احتفظ بـLICENSE وNOTICE كما وردت من المصدر، بما في ذلك التراخيص المنفصلة للأوزان والبيانات والمكونات الفرعية.
5. لا تستخدم Browser Use REPL أو OpenEidon shell/REPL كبديل عن عزل نظام التشغيل أو بوابات LUNA. متصفح LUNA يستخدم تكامله الأصلي وبوابة الموافقات، لا تلك الـREPLs.

## إزالة التكرار

كان هناك مجلد ثانٍ `browser-use-upstream/` يحتوي نفس Snapshot المكوّن من 148 ملفًا؛ تمت مطابقة بصمات Git للملفات والمجلدات المشتركة، ثم توحيد النسختين في `browser-use/`. احتُفظ ببيانات الاستيراد الفريدة داخل `browser-use/UPSTREAM.md` وبملاحظات تكييف LUNA في `browser-use/LUNA_IMPORT_NOTES.md`.

## مثال إضافة وكيل A2A يدويًا

يحمّل main.py ملف integrations.json عبر IntegrationHub(custom_path=...). يمكن إضافة وكيل A2A في خاصية agents:

```json
{
  "agents": [
    {
      "name": "research_agent",
      "label": "وكيل البحث",
      "card_url": "https://agent.example.com/.well-known/agent-card.json",
      "key_env": "RESEARCH_AGENT_TOKEN",
      "key_header": "Authorization",
      "key_prefix": "Bearer "
    }
  ]
}
```

key_env اختياري لوكيل عام لا يتطلب مفتاحًا. لا تضع قيمة المفتاح داخل JSON؛ ضعها في .env أو بيئة التشغيل. يجب ألا يتصادم اسم الوكيل مع اسم تكامل موجود.

الأدوات التي تظهر بعد الإعداد هي a2a_discover وa2a_send_message وa2a_get_task. كل واحدة تتطلب موافقة network حية لمرة واحدة. يتم إرسال نص عادي فقط. لا يتم اكتشاف أو تسجيل أي وكيل تلقائيًا من الإنترنت.
- المرجع المحدث: مواصفة A2A v1.0.1 هي آخر إصدار منشور، بينما تظل قيمة البروتوكول المعلنة في Agent Card والترويسة `1.0` لأن التوافق يعتمد على Major.Minor ولا يتغير مع patch release. JSON-RPC binding يستخدم `application/json`.
