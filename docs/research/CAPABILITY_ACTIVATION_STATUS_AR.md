# Capability activation status — LUNA MASTER

This file distinguishes upstream projects from the LUNA-owned runtime. A copied
repository or research snapshot is not considered enabled. "Adapted" means the
corresponding user-facing capability is implemented by LUNA code; it does not
mean the upstream framework itself is installed or running.

## Runtime wiring

- `IntegrationHub.tool_specs()` now loads the built-in Agent Skills registry and
  exposes `list_skills`, `use_skill`, and `read_skill_resource` to the tool agent.
  Skills are guidance/data only: their scripts are not executed and they grant
  no additional permissions.
- The tool agent also exposes `luna_capability_status`, a local-only diagnostic
  for all 32 reviewed capabilities and projects.
- The status report is computed from the actual code paths, platform and optional
  dependencies at runtime. It does not make network calls or silently download
  packages/models.
- Tool permissions are assigned per action: local status/search tools are read-only; memory/reminder/file changes require explicit confirmation and the matching central permission; model-backed delegation and remote voice-service startup are hidden in private mode.

## Capability mapping

| Upstream project | LUNA runtime mapping | State meaning |
|---|---|---|
| Agno | `loky_agents.py` multi-agent council | Adapted; LUNA orchestrator, not Agno runtime |
| Aider | `loky_agent_loop.py`, `loky_patch.py` | Adapted; scoped project editing and tests |
| Browser Use | `loky_browser_agent.py` | LUNA-owned Playwright adapter; requires Playwright plus a provisioned Chromium browser |
| Data Science | `luna_data_analysis.py`, `luna_forecasting.py` | Local CSV profiling with explicit `privacy_read` approval; StatsForecast remains a separate optional forecasting dependency |
| Docling | `luna_docling.py` + `lok_capabilities.py::DocumentReader` | Optional PDF layout/table parser; only uses pre-fetched local model artifacts with offline flags and remote services disabled |
| Hardware Intelligence | `luna_system_diagnostics.py` | Local read-only CPU/RAM/swap/disk/uptime/process diagnostics via existing psutil dependency; temperature is platform-dependent |
| Network Intelligence | `luna_system_diagnostics.py`, `luna_capability_runtime.py` | Local interface/link/counter inspection omits IP/MAC; fixed TCP connectivity probe requires central network approval |
| Windows Sandbox | `luna_windows_sandbox.py` + `CapabilityRuntime` | Prepares a sanitized disposable workspace and .wsb only; never launches or executes commands |
| Outbound Credential Guard | `modules/foundation/outbound_guard.py`, `loky_agent_loop.py` | Bounded heuristic scan blocks known credential patterns before network/browser confirmation; not a complete DLP system |
| Hermes Agent | `loky_agents.py`, `lok_automations.py`, `loky_skills.py`, `luna_subagents.py`, existing ProactiveEngine | Partial; bounded specialist tasks have a persistent lifecycle and explicit run/retry through the existing orchestrator. Recurring reminders are separate. No arbitrary background agent-Cron execution or child spawning |
| Holix | `loky_skills.py` | Active through the tool agent; read-only skill activation |
| LangGraph | `loky_agent_loop.py` | Adapted; LUNA state loop, not LangGraph |
| Letta | `loky_memory_plus.py`, daily/dialog memory | Adapted; LUNA local stores, not Letta server |
| LiveKit Agents | `modules/voice/livekit_agent.py` + LUNA loopback model gateway | Optional AgentServer/AgentSession sidecar; requires LiveKit credentials and inference services |
| Mem0 | `loky_memory_plus.py`, `loky_embeddings.py` | Local semantic memory active; vector embeddings require opt-in Ollama setup |
| OpenHands | `loky_agent_loop.py`, `loky_patch.py` | Adapted; no OpenHands Docker/shell runtime |
| openWakeWord | `lok_wake_word.py` | Optional openWakeWord inference when the user supplies a compatible local model; default Arabic wake path remains Faster-Whisper |
| Pipecat | `modules/voice/pipecat_agent.py` + LUNA loopback gateway | Optional Small WebRTC pipeline using Whisper, LUNA ModelRouter, and Piper; Python 3.11+ and model setup required |
| Pydantic AI | LUNA `Tool` contracts and permission gate | Adapted; Pydantic AI package is not imported |
| pywinauto | `loky_windows_uia.py` (read-only hub inspection) + `loky_windows_native.py` via `screen_*` agent tools | Windows-only; optional dependency; read-only inspection plus permission-gated element control (invoke, set_text with read-back, focus, window state, bounded send_keys) |
| Qwen Open Computer Use | `loky_computer_agent.py` | Adapted; LUNA vision/computer driver, not Qwen CUA runtime |
| RealtimeSTT | `loky_speech.py` + VoiceWorker/ContinuousVoiceWorker | Selectable microphone-capture backend with realtime transcription callbacks; optional install, not the default capture path |
| Windows-MCP | UIA inspector + `loky_windows_native.py` control tools + computer agent | Partial; no Windows-MCP server; the LUNA-native UIA path performs gated element control, while the hub inspector stays read-only |

## What "enabled" requires on the target PC

- Browser Use adapter: install `requirements-optional.txt`, then run
  `python -m playwright install chromium`.
- Windows Sandbox workspace preparation requires a supported Windows edition with the Windows Sandbox optional feature and hardware virtualization enabled. Use `windows_sandbox_status` to check whether `WindowsSandbox.exe` is present; `prepare_windows_sandbox_workspace` creates a sanitized input snapshot, read-only input mapping, separate writable output folder and a `.wsb` file. It does not launch the sandbox; review the files and open the `.wsb` manually. Networking, clipboard, vGPU, audio/video input and printer redirection are disabled in the generated configuration.
- Docling PDF layout extraction is optional: install `requirements-docling.txt`, prefetch the required model artifacts yourself, and set `VEIO_DOCUMENT_BACKEND=docling`, `DOCLING_ARTIFACTS_PATH`, `HF_HUB_OFFLINE=1`, and `TRANSFORMERS_OFFLINE=1` before starting VEIO. The adapter sets `enable_remote_services=False`; missing/incomplete local artifacts cause an error instead of a hidden download. Docling source is MIT, but each model's license must be checked separately. The default remains pypdf with optional local Tesseract OCR.
- Local CSV analysis is available through `analyze_local_csv` after explicit `privacy_read` approval. It only reads CSV files under the project, Desktop, Downloads, Documents or Pictures folders; it is limited to 8 MB/10,000 rows and returns aggregate statistics rather than source rows or category values. The standard-library implementation adds no runtime package.
- pywinauto: install `requirements-optional.txt` on Windows.
- Mem0-style local vector retrieval: install/start local Ollama, install an
  embedding model yourself, and set `LOKY_EMBEDDING_PROVIDER=ollama` plus
  `LOKY_OLLAMA_EMBEDDING_MODEL` in the local `.env`.
- Wake word and voice input: microphone access, `sounddevice`, and the local
  Faster-Whisper model are required; the wake listener is explicitly user-enabled.
- LiveKit and Pipecat now have LUNA-owned sidecar adapters and a guarded process manager; they still require optional packages, a local gateway token, and LiveKit credentials/model access where applicable.
- Qwen CUA and Windows-MCP are represented by LUNA-native, permission-gated computer/UIA paths, not by running the original Qwen CUA model or Windows-MCP server.
- Hermes-inspired specialist task lifecycle is available through `modules/core/luna_subagents.py`: tasks are saved as queued/running/completed/failed/interrupted/cancelled, and a queued/failed/interrupted task runs or retries only after an explicit tool request and confirmation, through the single existing LUNA orchestrator. Restarting while a task is marked running changes it to interrupted; it is never auto-resumed. This is not a background worker, does not spawn child processes/agents, and does not invoke shell/tools. Recurring reminders remain in the separate local ProactiveEngine; arbitrary background prompt/tool Cron execution remains out of scope.
- RealtimeSTT, QwenCleo-ASR, VoiceTut-TTS, and openWakeWord are selectable optional speech paths. Their weights and optional runtimes are not bundled or downloaded until explicitly selected.

## Verification

Focused source and contract tests were added for the capability registry, skill discovery, memory/reminder permissions, voice sidecars, and their optional setup guards. This report does not claim a successful run on the target Windows machine; actual model loading, microphone capture, browser installation, OAuth, and LiveKit service access require local validation.

2026-12-13 دفعة التحقق الكامل: المجموعة الكاملة (306 ملف اختبار) تُشغَّل الآن شاملة
وحدتَي `proactive_engine` و`luna_avatar_companion` اللتين استُثنيتا سابقًا —
3562 ناجحًا / 51 تخطيًا موثق السبب / 0 فاشل، مع Vitest 316/316 وبناء avatar3d
ناجح. التفاصيل في
`docs/reports/VEIO_LAPTOP_UPSTREAM_AUDIT_AR.md`.


## Direct activation through LUNA's existing runtime

- `IntegrationHub` now binds the same `AGENT_ORCHESTRATOR` created by `main.py`. The tool agent can call `delegate_luna_specialist` or `run_luna_agent_council`; no second model router or separate orchestrator is created. Council calls are marked costly and always ask for confirmation.
- `IntegrationHub` also binds the existing `ProactiveEngine` reminder manager from `main.py`. The tool agent can list reminders, create one-shot or recurring reminders, and cancel by exact ID. Writes/cancellations require both a live user confirmation and the central `fs_write` permission. The existing Qt timer delivers due reminders and persists the schedule in the existing reminders store.
- The same hub binds the existing specialist orchestrator to `LunaSubagentManager`. The tool agent can create a queued specialist task, explicitly run/retry a queued/failed/interrupted task, inspect stored tasks, and cancel a queued task by its exact ID. Creation, execution, retry, and queued cancellation require confirmation plus the central `fs_write` gate; execution is also classified as costly because it consumes a model call. The manager stores bounded, redacted task data atomically under the ignored local `data/state/` directory. It does not resume automatically or interrupt an active model request.
- The scheduler supports the existing Arabic/English recurrence parser (interval, daily, weekdays, weekly); this is an active LUNA scheduling path rather than a separate Hermes daemon.


## Egyptian speech backends now wired

- **QwenCleo-ASR** is now a selectable real ASR backend in `loky_speech.transcribe()`. Set `LOKY_ASR_BACKEND=qwencleo` after installing `requirements-qwencleo.txt`; device, dtype, and Hugging Face model ID are configurable. The model remains lazy-loaded on first voice transcription, and the default stays Faster-Whisper until explicitly changed.
- **VoiceTut-TTS** is now a selectable real TTS backend in the existing `TTSWorker`. Set `LOKY_TTS_BACKEND=voicetut` after installing `requirements-voicetut.txt`; the existing Shakir voice maps to the VoiceTut Shaker speaker and Salma maps to Sarah. Output is generated as WAV and sent through the existing playback path. The default remains Edge TTS unless explicitly changed.
- Both model backends download their checkpoints only after explicit backend selection and first use. They require suitable PyTorch/CUDA or CPU resources; the model weights are not included in Git.


## RealtimeSTT وopenWakeWord كمسارات اختيارية فعلية

- مسار `ContinuousVoiceWorker` و`VoiceWorker` يستطيع استخدام `RealtimeSTT.AudioToTextRecorder` عند ضبط `LOKY_ASR_BACKEND=realtimestt`. هذا الوضع يدير التقاط الميكروفون بنفسه، ولذلك لا يجمعه LUNA مع مسجّل sounddevice آخر في الوقت نفسه. ثبّت `requirements-realtimestt.txt` في بيئة Python 3.11 أو 3.12 منفصلة عند الحاجة.
- مستمع التنشيط يستطيع استخدام `openwakeword.Model` عند ضبط `LOKY_WAKEWORD_BACKEND=openwakeword` وتوفير ملف نموذج محلي عبر `LOKY_OPENWAKEWORD_MODEL_PATH`. لا أضيف نموذجًا جاهزًا غير عربي أو ذا ترخيص أوزان غير مناسب، ولذلك يبقى المستمع العربي المبني على Whisper هو الافتراضي.

## LiveKit Agents وPipecat — خوادم صوتية موصولة فعليًا

أُضيفت بوابة محلية متوافقة مع OpenAI Chat Completions في `modules/voice/luna_voice_gateway.py`. تعمل على loopback فقط، تشترط رمز وصول عشوائيًا بطول 24 حرفًا على الأقل، وتستدعي نفس `ModelRouter.from_env()` المستخدم في LUNA. لا تحفظ مفاتيح مزودي النماذج في خدمة الصوت ولا تسجل نصوص المحادثة. تدعم الاستجابات العادية وSSE streaming.

- **LiveKit**: `modules/voice/livekit_agent.py` يشغّل `AgentServer` و`AgentSession`. الـLLM متصل ببوابة LUNA؛ STT/TTS يستخدمان LiveKit Inference ويحتاجان بيانات `LIVEKIT_URL` و`LIVEKIT_API_KEY` و`LIVEKIT_API_SECRET` وحساب/خدمات النماذج المناسبة.
- **Pipecat**: `modules/voice/pipecat_agent.py` يشغّل Development Runner وSmall WebRTC. التعرف Whisper محلي، والـLLM عبر بوابة LUNA، والصوت Piper محلي قابل لاختيار نموذج عربي. صفحة تجربة العميل المحلية تكون على `http://127.0.0.1:7860/client` بعد التشغيل.

### التثبيت والإقلاع

```powershell
python -m pip install -r requirements-voice-stack.txt
```

اضبط في ملف `.env` رمزًا عشوائيًا طويلًا في `LOKY_VOICE_GATEWAY_TOKEN`، ثم افتح نافذة مستقلة لكل خدمة:

```powershell
python -m modules.voice.luna_voice_gateway
python -m modules.voice.livekit_agent dev
python -m modules.voice.pipecat_agent --host 127.0.0.1 --port 7860
```

خدمة LiveKit تحتاج مفاتيح LiveKit ونماذج STT/TTS المسموح بها في حسابه. خدمة Pipecat تنزّل نموذج Piper العربي عند أول جلسة إذا لم يكن موجودًا في مجلد التخزين المحلي المحدد. تبقى كل هذه الاعتمادات خارج `requirements.txt` الأساسي حتى لا تثقل تشغيل LUNA العادي.

## الذاكرة: إتاحة الإدارة للوكيل

أُضيف ربط صريح لنفس كائن `SemanticMemory` الذي يستخدمه مسار المحادثة. أصبح وكيل الأدوات قادرًا على البحث، وإضافة معلومة، وتسجيل تصحيح إجرائي، ودمج التكرار، وعرض الإحصائيات، وحذف العبارات المطابقة. البحث والإحصائيات للقراءة فقط؛ الحفظ والتصحيح والدمج والحذف تتطلب تأكيد المستخدم وبوابة `memory_write`. يظل رفض الأسرار ومفاتيح API مفروضًا داخل طبقة الذاكرة نفسها، وليس اعتمادًا على وصف الأداة فقط.


**ملاحظة ترخيص Pipecat/Piper:** محرك `PiperTTSService` داخل Pipecat يستخدم حزمة `piper-tts` ذات ترخيص GPL-3.0. تم وضعه في اعتماد صوتي اختياري منفصل وليس في متطلبات تطبيق LUNA الأساسية. قبل تضمينه في مُثبّت موزّع أو منتج مغلق المصدر، يجب مراجعة أثر GPL؛ ويمكن استخدام خدمة Piper HTTP منفصلة بدل تضمين المحرك داخل عملية Pipecat. الصوت الافتراضي `ar_JO-kareem-medium` عربي أردني، وليس صوتًا مصريًا؛ مسار VoiceTut-TTS هو الخيار المصري المستقل داخل LUNA.


## Holix skills — نقل وتكييف للتشغيل داخل LUNA

نُقلت ست مهارات إرشادية إلى مجلد skills/ بصيغة LUNA الأصلية بعد إعادة كتابة الأوامر لتطابق الأدوات المتاحة فعلًا: holix-cron يستخدم مدير التذكيرات المتكرر في LUNA، وholix-extensions ينشئ مهارات SKILL.md آمنة بدل امتدادات Holix البرمجية، وholix-sdd-propose يطبق التخطيط بالمواصفات، وholix-self-diagnose يستعين بمراجع LUNA، وholix-subagents يفوض الوكلاء المتخصصين الحاليين، وweb-researcher يستخدم أدوات البحث وقراءة الصفحات في LUNA. لا تنقل هذه المهارات أوامر Holix الخاصة أو تمنح صلاحيات جديدة.


## تشغيل وإدارة خدمات الصوت من داخل الوكيل

أُضيف مدير عمليات محدود في `modules/voice/service_manager.py`، ووُصل إلى أدوات الوكيل:
- `luna_voice_services_status` يعرض حالة خدمات LUNA التي يديرها التطبيق والروابط المحلية.
- `start_luna_voice_service` يقبل `livekit` أو `pipecat`، ويتحقق من الحزم والمفاتيح، ويجهز بوابة LUNA أولًا. يبدأ على loopback فقط ويطلب موافقة الشبكة قبل التشغيل.
- `stop_luna_voice_service` يقبل `all` أو `gateway` أو `livekit` أو `pipecat`، ويوقف فقط العمليات التي بدأها LUNA في نفس جلسة التطبيق، مع طلب موافقة قبل الإيقاف.

يتم إيقاف الخدمات التي يديرها LUNA عند إغلاق التطبيق. لا يحاول المدير قتل خدمة بدأها المستخدم من Terminal خارجي. كما أن بوابة الصوت تستعيد اختيار مزود/نموذج LUNA المحفوظ في `provider_selection.json`، بينما تظل مفاتيح API مقروءة من متغيرات البيئة فقط.


## دخول الخدمات وإيقافها من داخل LUNA

بعد تثبيت `requirements-voice-stack.txt` وضبط `.env`:
- اكتب `حالة خدمات الصوت` لقراءة الحالة من أداة `luna_voice_services_status`.
- اطلب من LUNA تشغيل `pipecat` أو `livekit`؛ الأداة `start_luna_voice_service` تتحقق من المتطلبات وتطلب موافقتك قبل التشغيل.
- اكتب `أوقف خدمات الصوت` أو اطلب إيقاف خدمة محددة؛ `stop_luna_voice_service` لا يوقف إلا العمليات التي بدأتها LUNA.

عند إغلاق واجهة LUNA، يغلق التطبيق الخدمات التي يديرها قبل إغلاق طبقة التكاملات. الخدمات التي شغّلتها يدويًا خارج التطبيق لا يقتلها المدير.


**معاني حالات الحالة في لوحة التكاملات:** `running` = عملية خدمة بدأها LUNA وما زالت تعمل؛ `configured` = الحزم والإعدادات موجودة، لكنها لم تُشغّل؛ `stopped` = عملية كان LUNA يديرها توقفت؛ `partial` = بعض المتطلبات موجودة فقط؛ `needs_setup` = اعتماد أو إعداد أساسي ناقص. وجود الكود المرجعي أو كلمة `adapted` لا يعني أن خدمة upstream نفسها قيد التشغيل.

## أوامر مختصرة من محادثة LUNA

- `حالة التكاملات` يعرض قائمة الـ17 قدرة وحالتها مباشرة دون استدعاء نموذج سحابي.
- `حالة خدمات الصوت` يعرض حالة بوابة الصوت وLiveKit وPipecat.
- `شغّل Pipecat` أو `شغّل LiveKit` يوجّه إلى أداة التشغيل المحمية، ويطلب الموافقة قبل التشغيل.
- `أوقف Pipecat` أو `أوقف LiveKit` أو `أوقف خدمات الصوت` يوقف فقط الخدمات التي يديرها LUNA، مع موافقة قبل الإيقاف.



**متطلبات التحكم المرئي بالكمبيوتر:** وكيل الكمبيوتر الحالي ليس محرك Qwen CUA الأصلي. لتشغيل تكيف LUNA يلزم Windows، و`pyautogui` و`mss`، ومفتاح `GEMINI_API_KEY` للرؤية، ثم تفعيل إذن `computer_agent` صراحةً. في الوضع الخاص يتوقف لأنه يرسل لقطات الشاشة إلى Gemini. لا يقرأ أو يرسل الشاشة في الخلفية من تلقاء نفسه.


### توافق إصدارات التشغيل الحالية

- LiveKit sidecar يعتمد `livekit-agents>=1.9,<2`؛ وقت إعداد هذا الفرع كان إصدار PyPI المستقر الأحدث `1.9.1` (2 ديسمبر 2026).
- Pipecat sidecar يعتمد `pipecat-ai>=1.18,<2`؛ إصدار `1.18.0` نُشر في 5 ديسمبر 2026 ويتطلب Python 3.11 أو أحدث. مدير الخدمة يرفض تشغيله من مفسّر أقدم برسالة واضحة بدل فشل غامض.


## تثبيت المكونات الاختيارية على جهاز Windows

ابدأ بحزم المتصفح وواجهة Windows UIA:

\`\`\`powershell
python -m pip install -r requirements-optional.txt
python -m playwright install chromium
\`\`\`

للخدمات الصوتية LiveKit وPipecat (Python 3.11 أو أحدث):

\`\`\`powershell
python -m pip install -r requirements-voice-stack.txt
\`\`\`

أنشئ رمزًا محليًا طويلًا في \`.env\` باسم \`LOKY_VOICE_GATEWAY_TOKEN\`، ثم اضبط بيانات LiveKit عند اختيار LiveKit. لا تضع المفاتيح في Git.

للتعرف الفوري RealtimeSTT:

\`\`\`powershell
python -m pip install -r requirements-realtimestt.txt
\`\`\`

لـQwenCleo-ASR وVoiceTut-TTS: ثبّت أولًا إصدار PyTorch المتوافق مع CPU/CUDA الخاص بجهازك، ثم ثبّت الملف المطلوب فقط:

\`\`\`powershell
python -m pip install -r requirements-qwencleo.txt
python -m pip install -r requirements-voicetut.txt
\`\`\`

بعدها اختر المحرك المطلوب في \`.env\`:
- \`LOKY_ASR_BACKEND=qwencleo\` أو \`LOKY_ASR_BACKEND=realtimestt\`
- \`LOKY_TTS_BACKEND=voicetut\`
- \`LOKY_WAKEWORD_BACKEND=openwakeword\` مع مسار نموذج محلي صالح في \`LOKY_OPENWAKEWORD_MODEL_PATH\`

أوزان QwenCleo وVoiceTut لا توجد داخل المستودع، وتُحمّل عند أول استخدام بعد اختيار المحرك. openWakeWord لا يأتي مع نموذج عربي باسم LUNA؛ لا تستخدم نموذجًا لا تملك حق استخدام أوزانه.

## أوامر المحادثة المباشرة

- \`حالة التكاملات\` — يعرض حالة القدرات السبعة عشر.
- \`حالة خدمات الصوت\` — يعرض حالة gateway وLiveKit وPipecat.
- \`شغّل Pipecat\` / \`شغّل LiveKit\` — يبدأ الخدمة بعد موافقتك والتحقق من الإعداد.
- \`أوقف Pipecat\` / \`أوقف LiveKit\` / \`أوقف خدمات الصوت\` — يوقف الخدمات التي بدأها LUNA فقط.
- \`شغّل كلمة التنشيط\` يبقى خاضعًا لموافقة تشغيل الميكروفون في الواجهة؛ لا يعمل مستمع التنبيه دون تفعيل المستخدم.

وضع الخصوصية يمنع بدء خدمات الصوت الشبكية والتفويض إلى النموذج السحابي. التحكم المرئي بالكمبيوتر يتطلب Windows و\`GEMINI_API_KEY\` وصلاحية \`computer_agent\` صريحة، ويرسل لقطات الشاشة إلى Gemini؛ لذلك لا يعمل في الوضع الخاص.


## Hermes-inspired subagent task lifecycle — adapted in VEIO

The MIT-licensed Hermes Agent lifecycle references and Holix subagent/supervisor patterns informed a VEIO-owned implementation in `modules/core/luna_subagents.py`; upstream modules are not imported or run.

The existing `CapabilityRuntime` binds this manager to the same `AGENT_ORCHESTRATOR` already created by `main.py`. The tool agent exposes:
- `create_luna_subagent_task` — saves a bounded queued task; write confirmation and the central `fs_write` permission are required.
- `run_luna_subagent_task` — explicitly runs or retries one queued/failed/interrupted task; this costs a model call and requires confirmation.
- `list_luna_subagent_tasks` and `get_luna_subagent_task` — local read-only inspection.
- `cancel_luna_subagent_task` — cancels a queued task only; it cannot forcibly cancel an in-flight model request.

Task history is local under `data/state/subagent_tasks.json`, written atomically and excluded by `.gitignore`. Stored text/results are bounded and passed through VEIO's existing secret redaction. A process restart marks a persisted running task as interrupted rather than replaying the model call. No shell, arbitrary tool execution, background scheduler, child process, worktree, or autonomous continuation is enabled.

The feature is an explicit, bounded VEIO adaptation; it does not mean the full Hermes or Holix runtime is installed, and actual test execution on the target Windows machine remains a separate validation step.


## Hardware and network diagnostics — implemented with existing dependencies

- `luna_system_health` is local/read-only and returns bounded CPU, logical core count, RAM, swap, system-drive usage, uptime and process count. Temperature data is included only if the operating system exposes it through psutil; no thermal-control or automatic optimization action is performed.
- `luna_network_interfaces` reports interface up/down state, link speed, MTU and byte counters. It intentionally does not collect or return IP addresses or MAC addresses.
- `luna_test_internet_connectivity` performs a single TCP handshake to the fixed `1.1.1.1:443` endpoint. It sends no application payload, does not accept arbitrary targets, and is marked `permission=network` plus live confirmation in ToolAgent. It is omitted in private mode because it is not local-only.
- Dependency: `psutil` is already in the base `requirements.txt`; no new runtime package is required. The diagnostics remain read-only and never change system configuration or processes.
- Evidence: `modules/core/luna_system_diagnostics.py`, `modules/core/luna_capability_runtime.py`, `tests/test_luna_system_diagnostics.py`, and `tests/test_capability_runtime.py`. Device-specific thermal reporting still requires a Windows hardware check.


## Docling — optional offline PDF layout and table parser

- Reviewed upstream: [docling-project/docling](https://github.com/docling-project/docling), MIT source license; release `v2.156.0` published 2 December 2026. The pinned integration uses `docling-slim[format-pdf,models-local]==2.156.0` in a separate `requirements-docling.txt`.
- The VEIO adapter is `modules/core/luna_docling.py::DoclingPDFReader`. It uses the official `DocumentConverter` / `PdfPipelineOptions` path with table structure enabled, OCR disabled (the existing Arabic Tesseract path remains available), and `enable_remote_services=False`.
- Activation is deliberately explicit: `VEIO_DOCUMENT_BACKEND=docling`, an existing local `DOCLING_ARTIFACTS_PATH`, and both `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`. There is no automatic model download, URL input, or cloud OCR.
- The default PDF path remains pypdf plus the existing local Tesseract fallback. Docling is not added to `requirements.txt`, `requirements-optional.txt`, or the default Windows package; model artifacts are not bundled. Review separate license terms for downloaded model weights before use.
- Tests use a fake Docling SDK to verify the API contract and offline/remote-service guards. They do not validate real model quality or Windows performance.


## Local CSV data profiling — read-only and approval-gated

- `modules/core/luna_data_analysis.py::LunaDataAnalyzer` profiles CSV files using Python's standard library; the optional StatsForecast adapter remains separate for time-series forecasting.
- The tool `analyze_local_csv` is local-only and always asks for the central `privacy_read` approval before reading a path. Allowed roots are the VEIO project directory and the user's Desktop, Downloads, Documents, and Pictures folders.
- Limits: 8 MB per file, 10,000 rows, 100 columns, 2,000 characters per cell. It reports row/column counts, duplicate rows, missing values, distinct counts, and numeric min/max/mean/median. It does not return raw rows or categorical values, execute spreadsheet formulas, or access arbitrary filesystem paths.
- Evidence: `tests/test_luna_data_analysis.py` and the tool contract in `tests/test_capability_runtime.py`. The data-science system remains partial until charting, broader dataset operations, and Windows device validation are completed.


## Outbound credential guard — network and browser tools

- `modules/foundation/outbound_guard.py::find_outbound_secrets` scans bounded tool arguments for common provider keys, access tokens, private-key headers, credential assignments and sensitive credential fields.
- `ToolAgent._permission` calls it before showing a network/browser confirmation prompt and before creating a central approval. If a credential pattern or scan-limit condition is found, the action is blocked and only the detected credential categories are returned; matched values are never returned.
- The detector is heuristic and fail-closed on its traversal limits. It is not a general DLP engine and does not replace least-privilege OAuth, secret storage, or the owner's cloud privacy policy.
- Skill resource reads refresh the registry before each access, so deleting a skill manifest or revoking project trust removes access to its references immediately.
- Evidence: `tests/test_outbound_guard.py`, `tests/test_tool_agent_permission_gate.py`, and `tests/test_agent_skills.py`.

## Real Windows UIA element control through LUNA's agent tools

- `modules/services/agent_tools.py` wires `screen_list_windows`, `screen_inspect_window`,
  `screen_click`, `screen_type`, `screen_focus_control`, `screen_activate_window`,
  `screen_window_action`, and the new `screen_send_keys` to the LUNA-owned
  `loky_windows_native.py` pywinauto adapter. Mutating actions require explicit agent
  confirmation plus the central `app_control` gate at effect time (fail-closed), and
  respect emergency stop, private mode, `screen_local_view_enabled` and
  `screen_understanding`.
- Password fields are never written or read back, secret-like UI values are redacted,
  `set_text` reads back the control value to report verified/mismatch/unavailable, and
  `send_keys` (bounded to 80 characters, Alt+F4 refused) reports
  `verification=not_checked` and asks the agent to re-inspect the window before
  claiming success.
- The IntegrationHub `windows_ui_*` tools remain deliberately read-only; the capability
  registry rows for `pywinauto` and `windows_mcp` now reflect this wired control path.


## Git Worktrees — مساحات برمجة معزولة للوكلاء

- التنفيذ المملوك لـVEIO: `modules/core/luna_git_worktrees.py::LunaGitWorktreeManager`، ويستخدم Git CLI الأصلي دون استيراد محرك Cursor أو Antigravity أو Devin المغلق المصدر.
- الأدوات المربوطة في `CapabilityRuntime`: `create_agent_worktree` و`list_agent_worktrees` و`remove_agent_worktree`.
- يجب أن يكون المستودع المطلوب داخل مساحة العمل التي تم تمريرها إلى VEIO. تنشأ المساحات في مجلد شقيق مُدار بجوار جذر المستودع لتجنب تداخل Worktree داخل Worktree.
- أسماء الفروع محصورة في `veio-agent/*`، ويُحوّل مرجع الأساس إلى commit SHA قبل إنشاء المساحة.
- الإنشاء والإزالة يتطلبان موافقة حية وتصريح `fs_write`. القائمة قراءة فقط.
- الإزالة لا تستخدم `--force`؛ أي مساحة بها تغييرات غير محفوظة تظل موجودة. ولا يحذف VEIO الفرع أو يدمجه أو يدفعه إلى GitHub.
- إنشاء مساحة العمل لا يشغّل كوداً ولا يمنح الوكيل صلاحية shell. ربط كل مهمة فرعية بمساحة مستقلة، وتوجيه أدوات تعديل الملفات إلى جذر مساحة المهمة، والدمج بعد مراجعة واختبارات، ما زالت خطوات لاحقة.
- الاختبارات: `tests/test_luna_git_worktrees.py` و`tests/test_luna_git_worktree_runtime.py`. يلزم تشغيلها في CI ثم إجراء اختبار على Windows قبل إعلان الجاهزية على جهاز المستخدم.

## تحديث تنفيذ 13 ديسمبر 2026

- أضيف بحث عميق متعدد المراحل في `modules/core/loky_deep_research.py` وربط بـ`WebIntelligence.research(deep=True)`؛ انظر `tests/test_luna_deep_research.py`. الحالة: تنفيذ موجود، يحتاج تشغيل واختبار حقيقي.
- أضيف `modules/core/integrations/veio_link_transport.py` وربط بخادم الهاتف في `modules/core/integrations/loky_link.py`. الافتراضي loopback؛ TLS للشبكة؛ HTTP غير المشفر opt-in لشبكة خاصة فقط. انظر `tests/test_veio_link_transport.py`. الحالة: تنفيذ موجود، يحتاج اختبار Windows/هاتف.
- لا يتم احتساب تطبيق Android أو iOS مكتملًا؛ الموجود في `docs/research/imported/lobsterai-mobile/` مصادر مرجعية جزئية فقط. Device Scopes وanti-replay غير مكتملين.
- فحوص GitHub Actions لهذه الدفعة انتهت بالفشل دون تفاصيل خطوات/سجلات، ولا يمكن نسب الفشل إلى التغييرات أو اعتباره نجاحًا؛ يجب إعادة تشغيل CI عند توفر سجل قابل للقراءة.


## تحديث 13 ديسمبر 2026 — صلاحيات الهاتف

- تم ربط نطاقات صلاحيات لكل جهاز: الشات، السجل، قراءة الذاكرة، كتابة الذاكرة، والتحكم بالكمبيوتر.
- اقتران الهاتف لا يمنح صلاحية التحكم؛ على المالك منحها لكل جهاز بشكل منفصل.
- الأجهزة القديمة تحتفظ بقدرات الشات/السجل/الذاكرة دون ترقية صلاحية التحكم.
- الملفات المعدلة/المضافة: `modules/core/integrations/loky_link.py` و`tests/test_pc_remote.py`.
- الحالة: تنفيذ موجود يحتاج اختباراً حقيقياً على Windows وعميل هاتف؛ حماية replay والتقسيم الأدق للصلاحيات لم يكتمل.

## تحديث 13 ديسمبر 2026 — عميل Android الأصلي

- أضيف مشروع Android Compose مملوك لـVEIO في `apps/android/`.
- الاقتران يستخدم كود VEIO، والتوكن يخزّن عبر Android Keystore AES/GCM، والاتصال HTTPS فقط.
- تم ربط الشات والسجل وقراءة صلاحيات الجهاز وحالة PC والتحكم السريع allowlisted.
- لا يمنح التطبيق نفسه صلاحية PC عند الاقتران؛ تمنح من VEIO desktop لكل جهاز.
- أضيف Workflow `.github/workflows/android-companion.yml` لاختبار Gradle وبناء Debug APK.
- الحالة: كود المشروع أضيف؛ APK وGradle وEmulator/الجهاز الحقيقي لم يُتحقق منها بعد.
