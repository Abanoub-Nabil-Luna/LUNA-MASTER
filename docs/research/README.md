# فهرس أبحاث GitHub ومكتبة الاستيراد

هذا المجلد هو سجل البحث والمراجعة للمشروعات الخارجية التي تمت مقارنتها مع VEIO، مع استمرار ظهور LUNA/LOKY في أسماء الوحدات والتقارير التاريخية. لا تساوي عبارة «منقول» أو «محفوظ» أن الشيفرة تعمل داخل التطبيق؛ حالة كل عنصر محددة أدناه.

## قواعد تنظيم المصدر

| المكان | الاستخدام | هل يعمل داخل LUNA؟ |
|---|---|---|
| `docs/research/` | تقارير المقارنة، قرار الاحتفاظ أو التكييف، ومراجع المصدر | لا؛ وثائق |
| `docs/research/imported/<project>/` | مقتطفات مختارة من المصدر الأصلي ومهارات مرجعية مع روابط/تراخيص | لا؛ مرجع للمراجعة |
| `third_party/<project>/` | نسخة مصدرية خارجية أوسع محفوظة مع الترخيص وبيانات upstream | لا، إلا إذا ذُكر تكامل LUNA-native منفصل |
| `modules/` | تنفيذ LUNA الذي يدخل في التطبيق | نعم حسب الاستدعاء والاختبارات |
| `THIRD_PARTY_LICENSES/` | نصوص تراخيص لمكونات تم تكييفها أو اعتمادها كاعتماد اختياري | لا؛ إشعارات قانونية |

## تكييف DeepSeek Harness

- [تقرير التكييف والفجوات](DEEPSEEK_HARNESS_ADOPTION_AR.md): ما تم دمجه في VEIO، وما لم يتم استبداله بعد، وحدود التحقق والترخيص.

## نسخ المصدر الأوسع في `third_party/`

| المشروع الأصلي | المسار داخل المستودع | ما تم الاحتفاظ به | الحالة والسبب |
|---|---|---|---|
| [Browser Use](https://github.com/browser-use/browser-use) — MIT | `third_party/browser-use/` | Snapshot من 148 ملفًا، commit `f109c3840bbbc707277928d5ffc0b3d3626f261b`، مع LICENSE وUPSTREAM وLUNA_IMPORT_NOTES | مرجع فقط. لا نشغّل REPL أو agent loop الأصلي لأنه ليس Sandbox وقد يصل إلى ملفات وبيئة العملية. يوجد Adapter مستقل مملوك لـLUNA. |
| [OpenEidon](https://github.com/Yelt-sk/OpenEidon) — Apache-2.0 | `third_party/openeidon/` | حزمة مصدرية مختارة واختبارات، مع LICENSE وNOTICE وIMPORT_NOTES؛ دفعة لاحقة أضافت 375 ملفًا | مرجع للمقارنة. لم يتم إدخال محرك OpenEidon أو أدوات shell/REPL/telemetry الخاصة به إلى التشغيل. |
| [LobsterAI](https://github.com/netease-youdao/LobsterAI) — MIT | `third_party/lobsterai/` | 480 ملفًا منتقىً مطابقًا لبصمة upstream؛ تشمل Office وDesktop Companion وSkill Creator وIMAP/SMTP بجانب الوكيل والمتصفح والذاكرة والأمان والاختبارات | مرجع فقط؛ واجهات Electron/React غير موصولة بتشغيل Python/PySide6، والمهارات/البريد لا يتم تفعيلها تلقائيًا. |
| [QwenCleo-ASR](https://github.com/MohammedAly22/QwenCleo-ASR) — Apache-2.0 | `third_party/QwenCleo-ASR/` | كود inference والتطبيع والتقسيم المتدفق وCLI وModel Card | Adapter اختياري موصول عبر `LOKY_ASR_BACKEND=qwencleo`؛ يحتاج PyTorch وحزمة `qwencleo-asr` وcheckpoint محليًا. لا توجد أوزان في المستودع ولا تنزيل تلقائي. |
| [VoiceTuT-TTS](https://github.com/MohammedAly22/VoiceTuT-TTS) — Apache-2.0 | `third_party/VoiceTuT-TTS/` | محرك inference وتطبيع العربية المصرية وسجل المتحدثين وCLI | Adapter اختياري موصول بـ`TTSWorker` عند `LOKY_TTS_BACKEND=voicetut`؛ يحتاج OmniVoice وPyTorch وcheckpoint محليًا مع `reference_speakers/references.json`. |
| [MarkItDown](https://github.com/microsoft/markitdown) — MIT | `third_party/markitdown/` | Snapshot مثبت على upstream commit `06dd724d5ea980f03a25de87a02f5d25c68addd3`: 202 من 203 ملفات upstream، يشمل core/OCR/MCP/sample-plugin/tests/fixtures | مرجع فقط؛ تكامل LUNA التشغيلي عبر حزمة PyPI وadapter مستقل، ولا تُفعّل مكونات upstream من هذا المسار تلقائيًا |
| [NVIDIA NeMo Fabric](https://github.com/NVIDIA/NeMo-Fabric) — Apache-2.0 | `third_party/nemo-fabric/` | 14 ملفًا مختارًا مثبتًا على commit `c4083cbb15b36f4a7b83ebee739daaa841092c29`: عقد Adapter، Hermes/OpenHands/mini-SWE adapters، lifecycle وconformance | مرجع فقط؛ يُستخدم لتصميم Adapter مملوك لـVEIO، وليس لإدخال منصة Rust/SDK كاملة |
| [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) — MIT | `third_party/mcp-python-sdk/` | 57 ملفًا مختارًا مثبتًا على commit `77001c96f9507be0f4d009b83210a384a5e08bda`: client/session APIs وstdio وStreamable HTTP وcaching/subscriptions وOAuth/PKCE وعمليات Windows/POSIX واختبارات العميل والمصادقة | مرجع فقط؛ SDK v2 متعدد الحزم ويحتاج `mcp-types` واعتماديات إضافية. لا يُفعّل قبل مواءمة بوابة الموافقات وبيئة العمليات الفرعية |
| [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai) — MIT | `third_party/inspect-ai/` | 55 ملفًا upstream مثبتة مع README وUPSTREAM وUPSTREAM_BLOB_MANIFEST على commit `f43761f5f239acf4585df32d8e22d42fc881d5a3`: scorer/metric contracts، model-grading، cascade/choice/pattern scorers، categorical/aggregate metrics، approval lifecycle، docs/tests | مرجع فقط؛ لا framework runtime أو اعتماديات جديدة |
| [A2A Python SDK](https://github.com/a2aproject/a2a-python) — Apache-2.0 | `third_party/a2a-python/` | 30 ملفًا upstream مثبتة مع README وUPSTREAM وUPSTREAM_BLOB_MANIFEST على commit `3cf42e41727d944c91c636a1139ee696f2b3172b`: Agent Card resolver، JSON-RPC، JWS/JCS canonicalization vectors/signing example، version validation، interoperability/security tests | مرجع فقط؛ لا يُفعّل verifier أو REST/gRPC SDK |

## تدقيق أفضل المصادر والقدرات — 13 ديسمبر 2026

أُضيف [تدقيق أفضل المشاريع المفتوحة المصدر لتطوير VEIO / LUNA](VEIO_BEST_OF_GITHUB_AUDIT_2026-12-13_AR.md)، ويغطي Windows UIA وAndroid/iOS وGateway والاقتران الآمن والصوت والبحث العميق والذاكرة والملفات. أُضيفت معه مقتطفات مرجعية مثبتة المصدر والترخيص للمشاريع التالية: [Microsoft UFO²](imported/microsoft-ufo/README.md)، [GPT Researcher](imported/gpt-researcher/README.md)، [OpenClaw Pairing](imported/openclaw/README.md)، و[LobsterAI Mobile Clients](imported/lobsterai-mobile/README.md). جميعها مراجع قراءة فقط؛ لا تُحمّل إلى Runtime ولا تتجاوز بوابة VEIO.

## مقتطفات المصدر في `docs/research/imported/`

جميع المجلدات التالية مراجع غير مفعّلة تلقائيًا. تم الاحتفاظ بالملفات المختارة بدل نسخ إطار العمل كاملًا إلى مسار التشغيل:

| المجلد | المشروع/المصدر | حدود النقل |
|---|---|---|
| `crewai/` | [CrewAI](https://github.com/crewAIInc/crewAI) | ملفات منتقاة من agent/crew/task/memory؛ نمط التنسيق أعيد تطبيقه عبر Orchestrator LUNA وليس CrewAI runtime |
| `agno/` | [Agno](https://github.com/agno-agi/agno) | مرجع معماري للوكلاء |
| `aider/` | [Aider](https://github.com/Aider-AI/aider) — Apache-2.0 | خريطة المستودع، lint، فصل التخطيط عن التحرير؛ لا تُشغّل مباشرة بسبب اعتمادها على بنية Aider |
| `alexsay/` | [Alexsay](https://github.com/andreasbros/alexsay) — MIT | 25 ملفًا من محرك wake word والصوت والميكروفون وإلغاء الصدى AEC3 وتدريب النماذج؛ مرجع فقط، دون أوزان ONNX أو تسجيلات |
| `agent-skills-spec/` | [Agent Skills specification](https://github.com/agentskills/agentskills) — Apache-2.0 للكود وCC-BY-4.0 للوثائق | 6 وثائق/ترخيص upstream + README وUPSTREAM وUPSTREAM_BLOB_MANIFEST؛ specification وquickstart وbest-practices وevaluation وscript guidance | مرجع فقط؛ محمّل VEIO الحالي بقي كما هو، والسكربتات لا تُشغّل تلقائيًا |
| `browser-use/` | [Browser Use](https://github.com/browser-use/browser-use) — MIT | وحدات مختارة للـagent/browser/MCP/auth؛ ليست الـadapter التنفيذي الخاص بـLUNA |
| `hermes-agent/` | [Hermes Agent](https://github.com/NousResearch/hermes-agent) — MIT | الجدولة الدورية ودورة حياة الوكيل الفرعي وتجميع المهارات |
| `holix/` | [Holix](https://github.com/javded-itres/Holix) — MIT | مهارات subagents/SDD/diagnosis/cron/extensions ومقتطفات cron/MCP/security |
| `leon/` | [Leon](https://github.com/Leon-AI/Leon) | ملفات منتقاة للذاكرة المؤقتة ومدير الأدوات والمهلة؛ LUNA تستخدم الذاكرة وToolAgent الخاصين بها ولا تشغّل Leon runtime |
| `langgraph/` | [LangGraph](https://github.com/langchain-ai/langgraph) | state graph وPregel/runner/channel references |
| `letta/` | [Letta Code](https://github.com/letta-ai/letta-code) | مرجع للـagent harness والذاكرة والقنوات |
| `livekit-agents/` | [LiveKit Agents](https://github.com/livekit/agents) | مرجع لوكلاء الصوت والـagent lifecycle |
| `openvoiceos/` | [OpenVoiceOS](https://github.com/OpenVoiceOS/ovos-core) | ملفات منتقاة من skill manager/installer/upgrader؛ LUNA يحمّل SKILL.md كإرشادات فقط ولا يفعّل مثبت OVOS أو تنفيذ skill scripts |
| `mem0/` | [Mem0](https://github.com/mem0ai/mem0) — Apache-2.0 | موصلات الذاكرة والتضمينات؛ التكامل الفعلي أُعيد تنفيذه داخل LUNA ولا يستورد حزمة Mem0 |
| `openhands/` | [OpenHands](https://github.com/OpenHands/OpenHands) — MIT | مهارات تطوير واختبارات وعزل؛ لا تُفعّل أدوات الطرفية/الملفات دون Sandbox مستقل |
| `openhands-sdk/` | [OpenHands Software Agent SDK](https://github.com/OpenHands/software-agent-sdk) — MIT | 29 ملف مصدر مختارًا للـWorkspace المحلي/البعيد وحاويات Docker والجلسات وأمثلة العزل؛ مرجع فقط، Python >=3.12 ولا يوجد ربط تشغيلي |
| `open-interpreter/` | [Open Interpreter](https://github.com/openinterpreter/openinterpreter) — Apache-2.0 | 23 ملفًا من Windows Sandbox وعزل الملفات والعمليات وسياسات الأوامر والموافقات واختبارات Windows؛ مرجع فقط بلا تفعيل |
| `nemotron-3-ultra/` | [NVIDIA Nemotron 3 Ultra](https://github.com/NVIDIA-NeMo/Nemotron) — Apache-2.0 لمصدر المستودع؛ الأوزان بترخيص OpenMDW-1.1 منفصل | دليل الاستخدام وOpenScaffolding ودفتر vLLM؛ أُضيف NVIDIA NIM إلى ModelRouter الحالي، دون تنزيل الأوزان أو تغيير المزوّد الافتراضي |
| `openwakeword/` | [openWakeWord](https://github.com/dscripka/openWakeWord) — Apache-2.0 للكود | كود مرجعي؛ يوجد مسار اختياري عبر `lok_wake_word` وحزمة `openwakeword` عند توفير نموذج LUNA محلي مخصص. لا توجد أوزان عربية مضمّنة، ونماذج upstream لها ترخيص منفصل CC BY-NC-SA 4.0 |
| `pipecat/` | [Pipecat](https://github.com/pipecat-ai/pipecat) | pipeline/processors/transports للوقت الحقيقي |
| `pydantic-ai/` | [Pydantic AI](https://github.com/pydantic/pydantic-ai) | مرجع لعقود الأدوات ومخرجات النماذج |
| `pywinauto/` | [pywinauto](https://github.com/pywinauto/pywinauto) — BSD-3-Clause | عناصر UI Automation والـwrappers؛ التكييف في LUNA للقراءة فقط |
| `qwen-open-computer-use/` | [Qwen Open Computer Use](https://github.com/QwenLM/open-computer-use) — تراخيص متعددة للمكونات | مرجع driver/session/actions؛ الملفات الأصلية لا تُبنى أو تشغّل كحزمة LUNA |
| `realtimestt/` | [RealtimeSTT](https://github.com/KoljaB/RealtimeSTT) — Apache-2.0 | Snapshot مرجعي فقط؛ يوجد Adapter اختياري في `loky_speech.py` ويُثبّت عبر `requirements-realtimestt.txt` مع checkpoint محلي؛ لا أوزان مضمّنة |
| `windows-mcp/` | [Windows-MCP](https://github.com/CursorTouch/Windows-MCP) — MIT | مرجع للتحكم وUIA؛ أي تفعيل يظل خلف منظومة صلاحيات وموافقات LUNA |

بعض مجلدات المصدر تحتفظ بـLICENSE/NOTICE داخل `source/`، وبعضها يحتفظ بنسخة الترخيص بجوار README. تحقق من الملف المرافق للمصدر قبل إعادة استخدام أي مقتطف، خصوصًا إذا كان الترخيص يختلف بين الكود والأوزان أو المكونات الفرعية.



## مراجعة فجوات القدرات — 7 ديسمبر 2026

أُضيف [تقرير مقارنة القدرات والبدائل الأقوى على GitHub](GITHUB_CAPABILITY_GAP_REVIEW_2026-12-07_AR.md). يقارن تنفيذ Windows والتحليل المحلي والذاكرة والصوت والوكلاء والمتصفح والتقييم، ويفصل بين البدائل التي تستحق تجربة عملية، والمراجع الموجودة بالفعل، والمشروعات غير المناسبة للتشغيل الافتراضي. التقرير يثبت commits المصادر ويضع اختبارات قبول قبل أي اعتماد؛ ولم يغيّر runtime أو يضف dependencies.

## ما أُعيد تكييفه داخل LUNA بدل استيراد إطار خارجي

| مصدر الفكرة | تنفيذ LUNA | سبب إعادة التنفيذ وحدود الأمان |
|---|---|---|
| Browser Use | `modules/core/loky_browser_agent.py` | Adapter Playwright مملوك لـLUNA بملف متصفح معزول وبوابة `browser` وفاحص URL/SSRF؛ لا يستورد Browser Use REPL أو MCP server أو cloud runtime. |
| Mem0 / Ollama embeddings | `modules/core/loky_embeddings.py::OllamaEmbedder` | خيار opt-in محلي على loopback فقط؛ لا يسحب نموذجًا تلقائيًا، ويتحقق من أبعاد/قيم المتجهات ويعود للبحث اللفظي عند الفشل. |
| OpenEidon agent-role prompts | `modules/core/loky_agents.py` | أدوار متخصصة داخل Orchestrator الحالي دون نقل أسماء أدوات OpenEidon أو منح صلاحيات جديدة. |
| OpenEidon apply-patch concept | `modules/core/loky_patch.py` | تنفيذ مستقل: جذر مشروع محدد، رفض path traversal/symlink/الملفات الحساسة، مطابقة hunks، موافقة `fs_write`، نسخة احتياطية وكتابة ذرية. |
| pywinauto UI Automation | `modules/core/loky_windows_uia.py` | فحص بنية النوافذ للقراءة فقط مع إخفاء حقول النص/الأسرار؛ لا click أو type أو تحكم تفاعلي. |
| Gladiator07/JARVIS | `modules/core/luna_google_calendar.py` و`modules/core/luna_integrations.py` | محول تقويم Google للقراءة فقط بنطاق OAuth محدود وموافقة شبكة؛ أزيل أسلوب pickle الخاص بالمصدر. الترخيص محفوظ في `THIRD_PARTY_LICENSES/Gladiator07-JARVIS-MIT.txt`. |
| QwenCleo-ASR | `modules/core/loky_qwencleo.py` + `loky_speech.py` | ASR اختياري عبر checkpoint محلي صريح؛ لا تنزيل أو fallback مخفي. |
| VoiceTuT-TTS | `modules/core/loky_speech.py::synthesize_voicetut` | TTS اختياري عبر checkpoint محلي وملف مراجع متحدثين؛ Edge TTS يظل الافتراضي. |
| RealtimeSTT | `modules/core/loky_speech.py::create_realtimestt_recorder` | التقاط ميكروفون اختياري مستقل؛ يتطلب مجلد Faster-Whisper محليًا ويملك الميكروفون وحده. |
| openWakeWord | `modules/core/lok_wake_word.py::WakeWordWorker` | كلمة تنبيه اختيارية بنموذج LUNA محلي؛ لا توجد أوزان عربية مضمّنة. |
| MarkItDown | `modules/core/lok_capabilities.py::DocumentReader` | حزمة PyPI اختيارية لتحويل المستندات المحلية؛ plugins معطلة والملفات المصدرية snapshot لا تُستورد إلى runtime. |
| Docling | `modules/core/luna_docling.py` + `DocumentReader` | محرك PDF تخطيط/جداول اختياري مثبت بإصدار محدد؛ يتطلب أوزانًا محلية جاهزة ووضع offline، ولا يشغّل خدمات بعيدة. |
| OpenEidon security | `modules/foundation/outbound_guard.py` | فحص محدود لبيانات أدوات network/browser قبل طلب الموافقة؛ يمنع credential patterns المعروفة ولا يدّعي أنه DLP شامل. |
| Microsoft Windows Sandbox | `modules/core/luna_windows_sandbox.py` | يجهز Snapshot منقّى وملف `.wsb` دون تشغيل؛ المدخل للقراءة فقط والمخرج مجلد منفصل قابل للكتابة مع تعطيل الشبكة. |

| Nixtla StatsForecast | `modules/core/luna_forecasting.py` | اعتماد اختياري لا يُحمّل إلا عند توفره؛ الترخيص محفوظ في `THIRD_PARTY_LICENSES/StatsForecast-LICENSE.txt`. |

تفاصيل التنفيذ والاختبارات في [سجل المكونات المعتمدة](GITHUB_COMPONENTS_ADOPTED.md)، و[تقرير تكييف OpenEidon](../reports/OPEN_EIDON_ADAPTATION_BATCH_2026-12-05_AR.md)، و[مقارنة JARVIS](JARVIS_FILE_IMPORT_COMPARISON_AR.md).

## ما لا يعنيه وجود هذه المراجع

- لا تُعتبر أي نسخة خارجية داخل `docs/research/imported/` أو `third_party/` اعتمادًا تلقائيًا أو كودًا موصولًا بالتطبيق.
- لا توجد أوزان QwenCleo-ASR أو VoiceTuT-TTS أو openWakeWord ضمن هذه الملفات.
- لا تُستخدم REPL أو shell أو cloud agents الخارجية بديلًا عن صلاحيات LUNA.
- قبل نقل أي مقتطف إلى `modules/`: راجع الترخيص ونسخة المصدر والاعتماديات والتوافق والأمان، ثم أعد تصميمه بعقود LUNA واختبارات سلوكية ومراجعة مصدر لكل ميزة.


### Docling — enhanced PDF layout extraction (opt-in)
The reviewed source is [docling-project/docling](https://github.com/docling-project/docling), MIT-licensed, release `v2.156.0` (2026-12-02). VEIO does not vendor the framework or bundle weights. It uses a pinned optional dependency file and a VEIO-owned adapter. Activation requires an existing local artifact directory and both Hugging Face offline flags; the SDK is explicitly configured with `enable_remote_services=False`. Model weights and their licenses remain separate from the source-code license.


### Windows Sandbox and outbound data protection

Microsoft Windows Sandbox is used only as an optional manual isolation target. VEIO prepares a sanitized workspace and configuration but never launches the sandbox or runs commands. The host input is mapped read-only, output is a separate writable directory, and networking/clipboard/vGPU/audio/video/printer redirection are disabled in the generated configuration. The user must review and open the `.wsb` file manually.

The outbound credential guard is a VEIO-native adaptation of the reviewed OpenEidon security boundary. It blocks credential-like patterns in network/browser arguments before consent or authorization. It is intentionally a heuristic with strict bounds, not a complete data-loss-prevention product.


### DuckDB — local tabular analytics (optional)

VEIO includes an optional, bounded DuckDB adapter for one local CSV/Parquet/JSON/JSONL/NDJSON file. It does not accept free-form SQL or return source rows/category values. File access is restricted to the validated source path and a private temporary spill directory; external access is disabled. Every analysis requires the existing privacy_read approval. The standard-library CSV analyzer remains available as the lightweight fallback. See [the 12 December adoption report](DUCKDB_ADOPTION_2026-12-12_AR.md).


### Full-baseline verification batch (2026-12-13)

The full 306-file test suite now runs including the previously excluded
`proactive_engine` and `luna_avatar_companion` modules: 3562 passed,
51 documented skips, 0 failures; Vitest 316/316 and the avatar3d build are
green. No upstream replacement decision changed in this batch — see
[the upstream audit](../reports/VEIO_LAPTOP_UPSTREAM_AUDIT_AR.md) and
[the replacement matrix](../reports/VEIO_LAPTOP_REPLACEMENT_MATRIX_AR.md).


### Native format conversion path (2026-12-13)

`CAP-format_conversion` no longer requires LibreOffice: a VEIO-native path
(python-docx / openpyxl / pypdf / Pillow / reportlab — all already required
dependencies) covers the 11-format allowlist with Arabic shaping for PDF and
formula-injection-safe XLSX cells, keeping the same atomic-publish contract.
LibreOffice remains an optional fallback for heavier conversions. See
[the stage-2 report](../reports/VEIO_LAPTOP_STAGE2_FORMAT_CONVERSION_SUITE_REPAIR_AR.md).
