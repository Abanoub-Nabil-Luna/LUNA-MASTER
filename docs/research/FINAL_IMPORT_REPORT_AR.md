# Final Import Report — LUNA-MASTER (2026-12-06)

Branch: `main`
Verified HEAD before this additional import: `325a99c860d1504eff5beadb3fb6415908829e77`

## Summary

- Imported reference files under `docs/research/imported/`: **716**
- Distinct imported project folders: **23**
- Additional project sources now included: **OpenHands Software Agent SDK, Alexsay, and Open Interpreter** (alongside OpenVoiceOS, Leon and CrewAI)
- Additional files in the three subsequent imports: **83**
- All additions are reference/source snapshots, not production integrations. No runtime feature is claimed as enabled.

## Project inventory (file count)

| Project folder | Files |
|---|---:|
| agno | 76 |
| aider | 6 |
| browser-use | 56 |
| crewai | 11 |
| hermes-agent | 35 |
| holix | 68 |
| langgraph | 46 |
| leon | 8 |
| letta | 2 |
| livekit-agents | 121 |
| mem0 | 8 |
| openhands | 7 |
| openhands-sdk | 31 |
| alexsay | 27 |
| open-interpreter | 25 |
| openvoiceos | 6 |
| openwakeword | 6 |
| pipecat | 85 |
| pydantic-ai | 58 |
| pywinauto | 7 |
| qwen-open-computer-use | 9 |
| realtimestt | 9 |
| windows-mcp | 9 |
| **Total** | **716** |

## Final continuation details

### OpenVoiceOS Core — 6 files
Source: https://github.com/OpenVoiceOS/ovos-core (dev)
License: Apache-2.0.
Selected: license, README, skill manager, skill installer and skill upgrades, plus LUNA integration notes.

### Leon — 8 files
Source: https://github.com/Leon-AI/Leon (develop)
License: MIT.
Selected: license, README, skill memory, tool manager/runtime, temporary memory and tool timeout, plus LUNA integration notes.

### CrewAI — 11 files
Source: https://github.com/crewAIInc/crewAI (main)
License: MIT.
Selected: license, README, agent builder, agent executor, crew/task/process orchestration, unified memory and storage backend/factory, plus LUNA integration notes.

## Additional import — OpenHands Software Agent SDK (2026-12-06)

Source: https://github.com/OpenHands/software-agent-sdk  
License: MIT — exact upstream license retained at `docs/research/imported/openhands-sdk/THIRD_PARTY_LICENSE.txt`.  
Pinned upstream commit: `9d2938b70f3b5c71c1d894882dbaa039f08c80af`.

Imported **29 upstream files** covering:
- SDK workspace contracts, local workspace, remote workspace, repository mapping and workspace factory.
- Agent Server Docker runtime: hybrid runtime, mediation, provisioning, proxy, per-conversation container registry, routing and storage.
- Runtime/session/workspace HTTP routing and session protocol.
- Docker, API and Apptainer sandbox usage examples.
- Upstream root/SDK/Agent Server project metadata and README.

Two local records were added alongside the 29 upstream files: an Arabic import note and an upstream pin/provenance manifest. **31 files** were added under `docs/research/imported/openhands-sdk/`. This brings the imported reference inventory from 633 files / 20 project folders to **664 files / 21 project folders** before the Alexsay and Open Interpreter batches.

**Compatibility / safety boundary:** this is a source reference only. Nothing was added to VEIO/LUNA runtime imports or dependency manifests, and no upstream code was executed. The inspected SDK and Agent Server declare Python `>=3.12`; the Agent Server also brings a substantial Docker/FastAPI/server dependency surface. Its container registry, proxy, credential and workspace operations require a dedicated isolation and permission review before any adaptation. Existing `openhands/` (7 skill/reference files) remains a separate folder and was not overwritten.

## Additional import — Alexsay voice/audio reference (2026-12-06)

Source: https://github.com/andreasbros/alexsay  
License: MIT.  
Pinned upstream commit: `f0eca45f650b66fff669527e7b7d56fc7fe9119f`.

Imported **25 upstream files** plus two local records (Arabic import note and pinned provenance manifest), for **27 files** under `docs/research/imported/alexsay/`. The selection covers the Rust wake-word engine and engine selector, LiveKit/Rustpotter paths, PCM/audio capture, WebRTC AEC3 echo cancellation through the `sonora` port, microphone client/tests, wake-word training configs/scripts, and related manifests/tests.

**Excluded intentionally:** ONNX model weights and recorded audio samples were not copied. The source includes models by `include_bytes!`, so the selected wake-model code is a review reference and is not a standalone build. The included LiveKit NOTICE/test-data notes remain with the source. Alexsay's provided model/config is for the “Alexsay” wake word; it is not a trained Arabic “لونا” model. No Rust dependencies or voice runtime were added to VEIO/LUNA.

## Additional import — Open Interpreter current official repository (2026-12-06)

Source: https://github.com/openinterpreter/openinterpreter  
License: Apache-2.0.  
Pinned upstream commit: `c26b3c78ecd1e1180091e74a281c6ddc1d7118a7`.

Imported **23 upstream files** plus two local records, for **25 files** under `docs/research/imported/open-interpreter/`. The selected snapshot covers Windows sandbox orchestration/configuration, filesystem/process sandboxing, permission policy/configuration, command approval requests, sandbox setup, protocol definitions, Cargo manifests and Windows-specific tests.

This is a partial reference snapshot from a large Rust/Codex-derived workspace. The code is tightly coupled to upstream crates; it was not made into a buildable standalone package, no Rust dependencies were added to VEIO/LUNA, and no command runner or sandbox module was enabled by this import.

The older community Python fork `endolith/open-interpreter` and the separate `openinterpreter/01` voice-interface repository are AGPL-3.0 and were not copied. Only the official current Apache-2.0 repository above was selected.

## Screening decisions / not imported

- Home Assistant Core: broad home-automation platform; not imported as a whole because its codebase is huge and most integrations are unrelated to LUNA's assistant runtime. Revisit only if LUNA needs specific device/home-control integrations.
- Microsoft AutoGen: repository is archived; retained as a research lead, not copied as a current dependency.
- Home Assistant Core and archived Microsoft AutoGen remain unimported as whole projects. The current official Apache-2.0 Open Interpreter repository is represented by a selected source snapshot; its AGPL-3.0 community Python fork and AGPL-3.0 `01` voice-interface repository were excluded.
- No claim is made that the GitHub search universe has been exhausted. This report closes the currently identified candidate set and records the additional screening decisions.

## Safety, licensing and integration status

- Preserve upstream copyright/license/NOTICE files where included.
- Individual model weights, datasets, plugins, optional engines and transitive dependencies may carry separate terms; the code repository license does not automatically license those assets.
- Do not run desktop-control or shell-execution modules unattended. Require explicit user consent for consequential actions, least privilege, audit logs, timeouts, and a recoverable stop mechanism.
- No dependencies were installed; no source was merged into LUNA's production runtime; no feature-level compatibility tests are represented by this import report.
- Before enabling any capability, perform a focused architecture review, dependency/license scan, static analysis, Windows-specific tests and regression suite.

## Count correction

Earlier conversational counts (132/164) were provisional and did not reflect the full recursive repository tree at the time. This report uses a fresh recursive Git tree enumeration and records the verified final count of **716 files across 23 imported project folders**.


## Addendum — NVIDIA Nemotron 3 Ultra (6 December 2026)

بعد لقطة الحصر الأصلية أعلاه، أُضيف مصدر جديد منتقى من المستودع الرسمي [NVIDIA-NeMo/Nemotron](https://github.com/NVIDIA-NeMo/Nemotron)، مثبت على commit `bd3d02a948eb41970330c32539dc5d95f50ea642`.

### الملفات الستة المضافة

- `docs/research/imported/nemotron-3-ultra/THIRD_PARTY_LICENSE.txt` — ترخيص Apache-2.0 الأصلي لكود ووثائق المستودع.
- `docs/research/imported/nemotron-3-ultra/upstream/Nemotron-3-Ultra-README.md` — دليل NVIDIA الرسمي للنشر وموارد النموذج.
- `docs/research/imported/nemotron-3-ultra/upstream/OpenScaffoldingResources-README.md` — إعدادات الربط مع NVIDIA NIM وOpenRouter وأدوات الوكلاء.
- `docs/research/imported/nemotron-3-ultra/upstream/vllm_cookbook.ipynb` — أمثلة المحادثة المتدفقة وtool calling وضبط reasoning.
- `docs/research/imported/nemotron-3-ultra/README.md` — ملاحظة LUNA العربية وحدود التوافق والتشغيل.
- `docs/research/imported/nemotron-3-ultra/UPSTREAM.md` — سجل المصدر والتثبيت والترخيص.

وبذلك يصبح مجموع مجلدات المصادر المرجعية **24 مشروعًا** ومجموع ملفاتها **722 ملفًا** (716 في اللقطة الأصلية + 6 ملفات لهذه الإضافة). هذا مجموع مجلدات `docs/research/imported/` فقط، ولا يشمل تحديثات كود VEIO أو التقرير نفسه.

### تكييف تشغيلي داخل VEIO

لم نكتفِ بحفظ الدليل: أُضيف NVIDIA NIM إلى `modules/core/lok_model_router.py` كمزوّد اختياري يستخدم الموجّه الحالي، مع alias باسم `nemotron`، والاعتماد على `NVIDIA_API_KEY`، والافتراضي `nvidia/nemotron-3-ultra-550b-a55b`، ونقطة النهاية `https://integrate.api.nvidia.com/v1`. أُضيفت إعداداته إلى `.env.example` واختبارات الوحدة إلى `tests/test_model_router.py`.

لا يتغير مزوّد VEIO الافتراضي؛ لا يُستخدم NVIDIA إلا عند اختيار `LOKY_PROVIDER=nvidia` وضبط المفتاح محليًا. لم تُنسخ أوزان النموذج أو تُثبت مكتبات vLLM/SGLang/TensorRT-LLM، ولم يُجر اتصال حي لأن مفتاح NVIDIA الخاص بالمستخدم غير موجود في المستودع.

مصدر كود المستودع ووثائقه Apache-2.0، أما أوزان النموذج فلها ترخيص مستقل OpenMDW License Agreement 1.1؛ لم تُنقل الأوزان.

### التحقق

GitHub Actions على commit الإضافة `ed7e528eb01bab9ddb563275648e221cd9e10bcd` انتهى بالفشل، لكن GitHub لم يُرجع خطوات المهمة أو سجلاتها (404/BlobNotFound). لذلك لا يمكن تحديد سبب الفشل ولا إعلان نجاح الاختبارات. اختبارات Nemotron أُضيفت إلى المجموعة ولم تحصل بعد على نتيجة تشغيل قابلة للفحص.


## Addendum — استكمال فجوات المصادر الخارجية المحددة (6 ديسمبر 2026)

بعد مراجعة ملفات VEIO الحالية ومصفوفة الفجوات وتقارير النقل السابقة، أُضيفت ثلاثة مصادر رسمية لم تكن ممثلة سابقًا بالقدر الكافي. نُقلت الأجزاء ذات الصلة فقط، مع تثبيت commit المصدر وحفظ الترخيص، ولم تُنسخ الأطر كاملة أو تُضاف إلى تشغيل التطبيق.

### 1. Agent Skills — المواصفة الرسمية (9 ملفات)

المصدر: https://github.com/agentskills/agentskills  
الترخيص: Apache-2.0 للكود وCC-BY-4.0 للوثائق.  
Pinned commit: `83021e2be457a9b6679148719c1f6074f0ad975e`.

تم نقل 6 ملفات upstream إلى `docs/research/imported/agent-skills-spec/upstream/`: المواصفة، quickstart، أفضل الممارسات، تقييم جودة المهارات، إرشادات استخدام السكربتات، وترخيص الوثائق. وأضيف ملفا README وUPSTREAM محليان وملف `UPSTREAM_BLOB_MANIFEST.tsv` ببصمات Git الأصلية.

قرار التوافق: محمّل VEIO `modules/core/loky_skills.py` يطبّق أساسيات frontmatter وprogressive disclosure وحدود الموارد وعدم تنفيذ السكربتات. مكتبة `skills-ref` الرسمية تصف نفسها كمرجع توضيحي لا كحزمة إنتاجية، لذلك لم تُنسخ أو تُفعّل كاعتماد بديل. لا تمنح `allowed-tools` صلاحيات مستقلة.

### 2. Inspect AI — مرجع تقييم الوكلاء (21 ملفًا)

المصدر: https://github.com/UKGovernmentBEIS/inspect_ai  
الترخيص: MIT.  
Pinned commit: `f43761f5f239acf4585df32d8e22d42fc881d5a3`.

تم نقل 18 ملف upstream إلى `third_party/inspect-ai/upstream/`، بينها scorer/metric contracts، model-graded scorer، accuracy metric، solver interface، approval model/policy، أدلة model grading/scorers/approval/sandboxing/datasets، واختبارات scoring وapproval. وأضيف ملفا README وUPSTREAM محليان وملف `UPSTREAM_BLOB_MANIFEST.tsv` ببصمات Git الأصلية.

قرار التوافق: هذا المرجع يغطي فجوة Evals التي ظهرت في بحث Phase 2، ولا يحل محل `loky_eval.py` أو ToolAgent أو بوابة الصلاحيات. لم تتم إضافة Inspect إلى requirements أو startup أو pytest collection؛ مكوناته مترابطة مع سجل المهام والنماذج والـlogs الخاص به.

### 3. A2A Python SDK — أمن البطاقة وتوافق البروتوكول (19 ملفًا)

المصدر: https://github.com/a2aproject/a2a-python  
الترخيص: Apache-2.0.  
Pinned commit: `3cf42e41727d944c91c636a1139ee696f2b3172b`.

تم نقل 16 ملف upstream إلى `third_party/a2a-python/upstream/`: Agent Card resolver، JSON-RPC transport وHTTP helpers، JWS signing/verification، JCS canonicalization، version validator، واختبارات resolver وJSON-RPC والتوقيع والتوافق، مع signing interoperability vectors. وأضيف ملفا README وUPSTREAM محليان وملف `UPSTREAM_BLOB_MANIFEST.tsv` ببصمات Git الأصلية.

قرار التوافق: عميل VEIO الحالي في `modules/core/luna_integrations.py` ما زال تنفيذًا مملوكًا للمشروع ومحدودًا بـJSON-RPC 1.0. يستمر برفض بطاقات JWS الموقعة حتى يُبنى تحقق آمن من التوقيع ومصدر المفاتيح ويُختبر داخل VEIO. لا تمثل هذه الملفات تفعيلًا للـSDK أو دعم REST/gRPC أو OAuth/mTLS.

### فحص المرشحين المستبعدين

- تمت مقارنة OpenAI Evals مع Inspect AI؛ لم تُنسخ حزمة OpenAI Evals كاملة لأن snapshot الحالي الأكبر والمناسب لمقاييس النماذج والأدوات والموافقات هو Inspect AI، ولتجنب تكرار framework ثانٍ.
- تمت مراجعة مكتبة `skills-ref` الخاصة بمواصفة Agent Skills؛ لم تُعتمد لأنها مرجع/أداة توضيحية حسب README الرسمي، ولأن VEIO يملك SkillRegistry بالفعل.
- لم تُنسخ بقية A2A SDK (خدمات الخادم، مخازن قواعد البيانات، migrations، gRPC/REST، plugins والـgenerated protobuf tree) لأنها خارج النقل المفيد لعميل VEIO الحالي، وتحتاج اعتماديات وتكاملات غير موجودة.

### الجرد النهائي بعد الإضافات

تم فحص شجرة GitHub recursive على الفرع `main`، وكانت `truncated=false`:

- `docs/research/imported/`: **731 ملفًا عبر 25 مشروعًا**.
- `third_party/`: **2,574 ملفًا** بما فيها فهرس المجلد، موزعة على 10 مشاريع مصدرية.
- إجمالي ملفات المستودع: **3,855 ملفًا**.

الأرقام السابقة تعداد فعلي لشجرة Git عند هذا الفحص، لا جمع تقديري من تقارير أقدم. ولا تعني أن كل الملفات تعمل داخل التطبيق؛ ملفات المصدر الخارجية هنا مراجع منتقاة ما لم يُذكر تكامل VEIO-native منفصل. لم يُجر تشغيل جديد لاختبارات Windows Actions ضمن هذه الدفعة، لذلك لا تُسجّل هذه الإضافات كاختبارات ناجحة.


## Addendum — الدفعة التالية من الملفات التي كانت غير منقولة (6 ديسمبر 2026)

تمت مراجعة النسخ المثبتة من Inspect AI وA2A Python وMCP Python SDK وLobsterAI، ومقارنة شجرة كل مصدر بما هو محفوظ فعلًا في LUNA-MASTER. نُقلت **58 ملفًا upstream إضافيًا** في هذه الدفعة، مع الحفاظ على مسارات المصدر وتراخيصه وبصمات Git.

### 1. Inspect AI — 19 ملفًا إضافيًا

المصدر: https://github.com/UKGovernmentBEIS/inspect_ai  
الترخيص: MIT.  
Pinned commit: `f43761f5f239acf4585df32d8e22d42fc881d5a3`.

نُقلت الملفات الناقصة التالية:
- dataset/task data model؛
- scorers إضافية للإجابة والتصنيف والمطابقة والرياضيات والتقييم متعدد المعايير؛
- مقياس mean؛
- approval helpers (approver/auto/call)؛
- solver chain وtool-use؛
- أدلة scoring workflow وlimits وtools؛
- اختبارات dataset/match/multi-scorer.

أصبحت النسخة تحتوي **37 ملف upstream**، موثقة في `third_party/inspect-ai/UPSTREAM_BLOB_MANIFEST.tsv`. ما زالت مرجعًا مستقلًا؛ لا تُستورد من runtime ولا تستبدل `loky_eval.py` أو ToolAgent أو بوابة الموافقة في VEIO.

### 2. A2A Python SDK — 9 ملفات إضافية

المصدر: https://github.com/a2aproject/a2a-python  
الترخيص: Apache-2.0.  
Pinned commit: `3cf42e41727d944c91c636a1139ee696f2b3172b`.

أضيف Agent Card helper، وثوابت وأخطاء البروتوكول، extension validator، push-URL validator، واختبارات الأخطاء والبطاقات والتكامل end-to-end وتوافق الإصدار. أصبحت النسخة تحتوي **25 ملف upstream** مع manifest كامل في `third_party/a2a-python/UPSTREAM_BLOB_MANIFEST.tsv`.

هذا استكمال مرجعي فقط؛ لا تزال بطاقات JWS الموقعة مرفوضة في عميل VEIO الحالي إلى أن يُنفَّذ verifier آمن ومتكامل مع سياسة الثقة وبوابة الشبكة.

### 3. MCP Python SDK — 20 ملفًا إضافيًا

المصدر: https://github.com/modelcontextprotocol/python-sdk  
الترخيص: MIT.  
Pinned commit: `77001c96f9507be0f4d009b83210a384a5e08bda`.

أضيفت حزمة `src/mcp-types/` كاملة (11 ملفًا تشمل README/pyproject وتعريفات JSON-RPC والأنواع وإصدارات البروتوكول)، بالإضافة إلى auth exceptions/utilities وclient-credentials وidentity-assertion extensions واختبارات bearer/OAuth lifecycle وWindows stdio.

أصبحت النسخة تحتوي **38 ملف upstream**، وكلها مدرجة في `third_party/mcp-python-sdk/UPSTREAM_BLOB_MANIFEST.tsv`. لا يزال هذا snapshot جزئيًا من الـSDK الكامل؛ لا يُشغَّل Server framework أو CLI ولا تُضاف اعتمادياته إلى متطلبات VEIO.

### 4. LobsterAI — 10 اختبارات إضافية

المصدر: https://github.com/netease-youdao/LobsterAI  
الترخيص: MIT للكود الجذري.  
Pinned commit: `83a7279d04da521d09a43b5119c74dba3659853d`.

أضيفت 10 اختبارات مرجعية عن command safety، skill frontmatter/payload/security، MCP tool filtering/sync، Office GUI guard، DOCX delivery وXLSX recalculation. أصبحت النسخة **480 ملف upstream**؛ تمت مطابقة الملفات الجديدة مع upstream Git blob SHA وإضافتها إلى `third_party/lobsterai/UPSTREAM_BLOB_MANIFEST.tsv`.

هذه اختبارات upstream فقط وليست جزءًا من مجموعة pytest الخاصة بـVEIO.

### استبعاد إلزامي بسبب الترخيص — مهارات Office في LobsterAI

تم فحص `SKILLs/docx/` و`SKILLs/pptx/` و`SKILLs/xlsx/`. لكل منها ملف `LICENSE.txt` خاص بـAnthropic يحظر استخراج مواد المهارة والاحتفاظ بنسخ خارج الخدمة، وكذلك النسخ والتوزيع وإنشاء أعمال مشتقة. لذلك **لم تُنسخ** أدلة المهارات أو سكربتاتها أو مخططات OOXML التابعة لها. ترخيص MIT الجذري لـLobsterAI لا يلغي الترخيص الخاص لهذه المجلدات. تظل مهارات Office الأصلية الخاصة بـVEIO هي المعتمدة.

### الملفات المتبقية التي لم تُنقل

- بقية Inspect AI وA2A وMCP تشمل أجزاء تشغيلية مرتبطة بإطاراتها الكاملة مثل model/log registries، server/gRPC/REST، persistence، generated protobufs، plugins وCLI. نسخها وحدها غير مكتمل وقد يوحي خطأً بأنها runnable؛ لم تُنقل.
- بقية واجهة LobsterAI تعتمد على Electron/React وIPC وواجهات renderer؛ لا يمكن إسقاطها مباشرة على تطبيق Python/PySide6. اختيرت اختبارات الأمن والتكامل المذكورة أعلاه بدل استنساخ الواجهة أو handlers غير المستخدمة.
- ملفات OOXML/XSD والمهارات المحمية بترخيص Anthropic تُستبعد من النقل للأسباب الموضحة أعلاه.

### الجرد الفعلي بعد هذه الدفعة

تم تعداد الشجرة recursive على GitHub في `main`، وكانت `truncated=false`:

- إجمالي المستودع: **3,914 ملفًا**.
- `docs/research/imported/`: **731 ملفًا عبر 25 مشروعًا**.
- `third_party/`: **2,633 ملفًا** ضمن 10 مجلدات مشاريع.
- النسخ المحدثة: Inspect AI **37** ملف upstream؛ A2A Python **25**؛ MCP Python SDK **38**؛ LobsterAI **480**.

تم التحقق من manifests بأعداد الأسطر المذكورة أعلاه. لم يتم تشغيل GitHub Actions أو pytest بسبب هذه الدفعة المرجعية، ولا تُسجّل كاختبارات ناجحة أو تكاملات runtime.


## Addendum — استكمال مراجع MCP وA2A (6 ديسمبر 2026)

بعد مراجعة شجرتي المصدر المثبتتين ومطابقة الملفات الموجودة مقابل الملفات upstream، تم استكمال **44 ملفًا إضافيًا** في دفعتين، مع الاحتفاظ بالمسارات الأصلية وتراخيص المصدر وبصمات Git.

### 1. MCP Python SDK — 21 ملفًا إضافيًا

المصدر: https://github.com/modelcontextprotocol/python-sdk  
الترخيص: MIT.  
Pinned commit: `77001c96f9507be0f4d009b83210a384a5e08bda`.

أُضيفت 8 وحدات مرجعية للعميل والجلسات: `client.py` و`context.py` و`caching.py` و`session_group.py` و`subscriptions.py` و`extensions/skills.py` و`_input_required.py` و`_probe.py`. وأُضيف دليلَا caching وidentity assertion، بالإضافة إلى 11 اختبارًا للعميل والامتدادات والاشتراكات والتخزين المؤقت والجلسات والـprobe والمدخلات المطلوبة وOAuth extensions ودورة حياة stdio على POSIX وWindows.

أصبحت النسخة تحتوي **57 ملف upstream** في `third_party/mcp-python-sdk/`، مع manifest من 57 سجلًا. إجمالي المجلد 60 ملفًا بما فيها README وUPSTREAM والـmanifest.

**حدود التوافق:** هذه ملفات مراجعة من SDK v2 وليست حزمة runnable؛ لم تُضف إلى `requirements.txt` أو startup ولم يتم تشغيلها داخل VEIO. ما زالت عملية تشغيل MCP stdio/OAuth تحتاج تكاملًا مملوكًا لـVEIO مع موافقة مركزية، وبيئة فرعية allowlist، وحدود موارد/زمن، وحفظ أسرار مشفر، واختبارات Windows مستقلة.

### 2. A2A Python SDK — 5 ملفات إضافية

المصدر: https://github.com/a2aproject/a2a-python  
الترخيص: Apache-2.0.  
Pinned commit: `3cf42e41727d944c91c636a1139ee696f2b3172b`.

أُضيف مثال Agent Card signing الرسمي، وملفا JCS canonicalization vectors بما فيهما حالات العمق، واختبار JCS، واختبار extension validator. أصبحت النسخة تحتوي **30 ملف upstream** في `third_party/a2a-python/`، مع manifest من 30 سجلًا. إجمالي المجلد 33 ملفًا بما فيها ملفات التوثيق المحلي.

**حدود التوافق:** إضافة هذه المراجع لا تعني قبول Agent Cards الموقعة. يظل عميل VEIO في وضع fail-closed ويرفضها حتى يتوفر verifier متكامل مع مصدر مفاتيح موثوق، وسياسة algorithms محددة، وحماية من JWK URL SSRF، واختبارات VEIO خاصة.

### التحقق والجرد بعد الإضافة

تم فحص شجرة `main` recursive على GitHub وكانت `truncated=false`:

- إجمالي ملفات المستودع: **3,956 ملفًا**.
- `docs/research/imported/`: **731 ملفًا** عبر 25 مشروعًا.
- `third_party/`: **2,675 ملفًا**.
- `third_party/mcp-python-sdk/`: **60 ملفًا** (57 upstream + 3 محلية).
- `third_party/a2a-python/`: **33 ملفًا** (30 upstream + 3 محلية).

تمت مطابقة كل سجل من سجلات MCP الـ57 وA2A الـ30 بثلاث جهات: المسار وبصمة blob في commit المصدر المثبت، وسجل الـmanifest، وبصمة الملف داخل شجرة VEIO المحلية. كانت نتيجة المطابقة **كلها exact**. لم تُفعّل هذه الدفعة وحدات runtime ولم تُسجّل اختبارات تشغيل جديدة؛ هي استكمال لمكتبة المراجع فقط.


### 3. Inspect AI — 18 ملفًا إضافيًا

المصدر: https://github.com/UKGovernmentBEIS/inspect_ai  
الترخيص: MIT.  
Pinned commit: `f43761f5f239acf4585df32d8e22d42fc881d5a3`.

أُضيفت أربعة أدلة رسمية للمقاييس وكتابة scorers وتعدد scorers والـsolvers؛ وخمسة scorer/metric modules (cascade وchoice وpattern وcategorical وaggregate)؛ وأربعة ملفات لدورة تطبيق الموافقات وتسجيلها وإدارة approver بشري؛ وخمسة اختبارات مركزة للـscorers والموافقة البشرية.

أصبحت النسخة تحتوي **55 ملف upstream** داخل `third_party/inspect-ai/`، مع manifest من 55 سجلًا. إجمالي المجلد 58 ملفًا بما فيها README وUPSTREAM والـmanifest.

**حدود التوافق:** لم يُضف Inspect إلى runtime أو dependencies أو test discovery في VEIO. هذه الملفات مرجع لتطوير نظام eval وscoring محلي؛ ولا تستبدل `loky_eval.py` ولا بوابة موافقات VEIO، ولا يُدعى أن الاختبارات upstream اجتازت بيئة Windows للمشروع.


### حالة GitHub Actions أثناء المراجعة

على commit `616de8575bf95ddc957c0bad99760589783e0b25` بدأ تشغيل `VEIO Windows validation and build` برقم `47707902379` وانتهى بـ`failure`. مهمة `Full test suite (Windows)` ظهرت فاشلة، ومهمة `Windows x64 package and verification` تم تخطيها. لكن GitHub أعاد `steps=null` و`logs_url=null`، ومحاولة تنزيل سجلات المهمة أعادت `404 BlobNotFound`. لذلك **سبب الفشل غير معروف**؛ لا توجد أدلة تسمح بنسبة الفشل إلى تغييرات هذه الدفعة أو الجزم بأن اختبارات البرنامج اشتغلت بالفعل. لم يتم إعلان نجاح CI.
