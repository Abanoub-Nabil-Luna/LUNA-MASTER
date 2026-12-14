# سجلات قرار الاعتماد — المصادر ذات التنفيذ الأصلي والاختياري (دفعة 2)

> **التاريخ:** 2026-12-14 · **رأس main:** `cff100c4` · **المرجع الحاكم:** `docs/THIRD_PARTY_ADOPTIONS.md` و`docs/plans/MASTER_CLOSURE_ROADMAP_2026-12-13_AR.md`
>
> هذه الوثيقة تغلق الفجوة رقم 1 من سجل الفجوات: سجلات قرار مفقودة للمصادر (3، 4، 5، 6، 7، 8، 12، 13) من خطة الدمج الرئيسية. كل قرار مبني على قراءة الملف الفعلي في main لا على ادعاء، وكل بند يحدد: المصدر، الحالة على الواقع، القرار، البدائل المرفوضة، والمتبقي.

---

## 3) LangGraph — قرار: تنفيذ أصلي بلا اعتماد خارجي

**الواقع على main:**
- `modules/core/features/veio_durable_runner.py` (18 KB): Checkpoint لكل خطوة (حفظ ذري: ملف مؤقت + replace)، مفتاح idempotency لكل خطوة، بروتوكول مصالحة صريح — الخطوة التي كانت `running` وقت الانهيار **لا تُعاد تلقائيًا أبدًا** حتى يصرّح الـexecutor، وretry/backoff للأخطاء المؤقتة فقط، وdead-letter عند تجاوز الحد، وpause/resume/cancel، وأحداث عبر EventBus.
- مفردات الحالة مشتقة من العقد المركزي `modules/foundation/tasks.py` (`legal_orchestrator_transition`) — لا قاموس حالات موازٍ.
- الطبقة المسطحة `modules/core/veio_durable_runner.py` مجرد توجيه وحدة (compat shim) بلا ازدواج.

**المطابقة بمفاهيم LangGraph:** StateGraph ≈ خطوات `DurableStep` بترتيب واعتماديات؛ Checkpointing ≈ الحفظ الذري لكل خطوة؛ Human-in-the-loop ≈ بوابة الصلاحيات المركزية + بروتوكول المصالحة الصريح؛ Interrupts ≈ pause/resume/cancel.

**القرار:** لا تُضاف `langgraph` كاعتمادية. السبب: (أ) الحاجة الفعلية مغطاة، (ب) الاعتماد يسحب مكدسًا أوسع على جهاز 8GB RAM، (ج) خطر إنشاء Runtime ثاني ينافس AgentTeamBoard/`foundation.tasks` — وهو محظور صراحة في خطة الدمج.

**المتبقي:** ربط Agent Teams كاملًا بهذا الـRunner (دفعة كود قادمة)، ولا شيء من هذا يُعد verified قبل تشغيل حقيقي.

## 4) Graphiti — قرار: Adapter اختياري موثق، والشبكة المعرفية الدائمة تبني جداول SQLite أصلية

**الواقع على main:**
- `modules/core/memory/loky_memory_graphiti.py` (7.8 KB): خيار صريح `LOKY_MEMORY_BACKEND=graphiti`، `graphiti-core` من `requirements-optional.txt` فقط، **لا شبكة ولا تثبيت تلقائي افتراضيًا**، ويلزم Neo4j صريح من المستخدم (يفضَّل محلي `bolt://127.0.0.1:7687`)، وواجهة مطابقة لشكل `VectorMemoryIndex` (add/search/close) عبر مصنع الذاكرة الموحد `loky_memory_factory.py`.

**القرار:** الاعتماد مسموح كخيار opt-in فقط وليس أبدًا الافتراضي؛ مطابقًا لقاعدة خطة الدمج «لا Neo4j كشرط تشغيل». شبكة المعرفة الزمنية الجديدة (Conversation Graph — الدفعة 6 من الخطة) تُبنى بجداول وعلاقات SQLite أصلية (FTS5 + بحث دلالي موجود) ولا تعتمد Neo4j؛ graphiti يبقى بديلًا اختياريًا لمن يشغّل Neo4j محليًا.

**المتبقي:** اختبار جهاز حقيقي مع Neo4j محلي قبل أي حالة verified؛ توثيق سلوك `graphiti` مع ذاكرة شخصية مستقرة عند تشغيل الاثنين.

## 5) Mem0 — قرار: اعتماد مزدوج موثق (نمط أصلي + طبقة اختيارية) خلف ذاكرة واحدة

**الواقع على main:**
- النمط الأصلي: `OllamaEmbedder` في `modules/core/loky_embeddings.py` (GITHUB_COMPONENTS_ADOPTED §5) — بدون أي حزمة mem0.
- الطبقة الاختيارية: `modules/core/memory/loky_memory_mem0.py` (5 KB): `LOKY_MEMORY_BACKEND=mem0`، إعداد **محلي صارم** — يرفض البدء بلا `LOKY_MEM0_CONFIG_PATH` أو `LOKY_MEM0_LLM_BASE_URL` (Ollama محلي)، مخزن FAISS محلي وhistory SQLite تحت `~/.veio/mem0_store`، لا نداء شبكة عن غير قصد ولا تنزيل أوزان تلقائي.

**القرار:** لا «Mem0 Memory ثانية». كلتا الطبقتين خلف مصنع الذاكرة الموحد وبنفس واجهة `add/search/close`، والمصدر الوحيد للحقيقة يبقى مخزن الذاكرة العام الحالي؛ mem0ai تخزين تقني اختياري وليس نظام ذاكرة موازيًا.

**المتبقي:** اختبار جهاز حقيقي (Ollama + نموذج مضمّن محلي)؛ تحديث هذا السجل بنتيجة القياس.

## 6) LiteLLM — قرار: جسر مزوّد اختياري داخل ModelRouter، لا Router ثانٍ

**الواقع على main:**
- `modules/core/providers/loky_litellm_backend.py` (2.4 KB): خيار صريح `LOKY_PROVIDER_BACKEND=litellm` يضيف مزوّد litellm **كآخر احتياط** في ProviderRouter؛ بلا المتغير لا يُستورد litellm إطلاقًا. `litellm.telemetry=False` قبل أي استدعاء؛ الأخطاء تُطبَّع باسم النوع فقط (لا محتوى قد يحمل مفاتيح)؛ المفاتيح تبقى في بيئة المستخدم.
- **حدود الترخيص موثقة في ترويسة الملف (مراجعة حيّة 2026-12-08):** نواة litellm MIT؛ `litellm/enterprise/` برخصة BerriAI التجارية المنفصلة — **هذا الجسر لا يستورد ولا يعتمد أي كود من ذلك المجلد**.
- القاطع (circuit breaker) والاحتياط يبقيان في ProviderRouter الأصلي.

**القرار:** مطابق لقاعدة خطة الدمج: لا Router ثانٍ، لا تعديل `MODEL_ROUTER.configure()` عام أثناء طلبات متوازية — اختيار المزود لكل طلب/Agent يبقى عبر مسار ProviderRouter لكل استدعاء. مفاهيم LiteLLM (fallback، retries، حدود) تُستعار كأنماط في طبقة التوجيه، لا كإطار مواز.

**المتبقي:** اختبار تكامل حقيقي مع مزود فعلي؛ توثيق قرارات التكلفة/الrate-limit عند تفعيل Multi-Provider (الدفعة 5 من الخطة).

## 7) LibreChat — قرار مبدئي: تجربة مستخدم مرجعية فقط (Reference-only)

**الواقع على main:** لا نسخ في `third_party/` ولا استيراد كود. مساحات Projects/Artifacts منفذة أصلًا (`veio_project_workspace.py`، `veio_artifact_workspace.py` باختباراتهما) قبل أي دراسة موثقة لمصدر LibreChat.

**القرار:** عند تطوير واجهة Projects في Frost UI (الدفعة 7 من الخطة)، تُدرس عقود البيانات وتدفق العمل من `api/server/routes/projects.js` و`packages/data-provider` **كنماذج تجربة مستخدم فقط** — لا نقل React/Node إلى PySide، لا نسخ كود، وProject لا يملك ذاكرة منفصلة. هذا السجل يثبت القرار مبدئيًا؛ أي عمل فعلي على الواجهة يستلزم وثيقة دراسة تفصيلية تُحدَّث هنا.

## 8) GPT Researcher — قرار: تكييف أنماط موثق في الترويسة نفسها، بلا اعتماد

**الواقع على main:**
- `modules/core/loky_deep_research.py` (16.6 KB) — ترويسته تصرّح حرفيًا: *"Adapted from the research planning / query expansion / report review patterns studied in GPT Researcher. It deliberately reuses VEIO's WebIntelligence HTTP, SSRF, central permission, provider, cache, and LLM paths. It does not import or run GPT Researcher's separate runtime or provider stack."*
- حدود صريحة في الكود: `MAX_QUERIES=6`، `MAX_RESULTS_PER_QUERY=7`، `MAX_PAGES=10`، `SEARCH_WORKERS=3`، مهلات 38/45 ثانية، وتنظيف استعلامات يرفض البيانات الشخصية/الحساسة عبر `looks_sensitive`، وتخطيط JSON آمن بحد أقصى 5 أسئلة فرعية مع سقوط آمن عند إخراج مشوه.

**القرار:** مرجع أنماط فقط (Reference-adaptation) — موثق الآن في هذا السجل رسميًا. لا تُضاف أي اعتمادية من GPT Researcher، ولا تُنقل واجهاته أو إعداداته.

**المتبقي:** ربط Deep Research بفريق الوكلاء والمتصفح وCanvas وفق الدفعة 10 من الخطة؛ تقييم جودة التقارير على استعلامات حقيقية.

## 12) HeadAudio — قرار: استبعاد مؤقت (لا أثر في المستودع)

**الواقع:** لا وجود للمصدر في `third_party/` ولا في سجلات البحث، ولا حاجة قائمة له اليوم: مسار تزامن الشفاه الأساسي (WordBoundary) واختياري (WhisperX) موثقان في البند 5 من خارطة الأفاتار.

**القرار:** يُفحص لاحقًا **فقط** إذا احتاج مسار الlip-sync لعمل من الصوت بلا نص أو توقيت (مثل مدخلات TTS خارجية بلا حدود كلمات). عند الفحص: قياس دقة مقارن بالمسار النصي على عينات مصرية وعلى صوت مشوش، ولا يصبح افتراضيًا قبل إثبات الجودة والأداء. حتى ذلك الحين يبقى استبعادًا موثقًا لا إهمالًا.

## 13) APScheduler — قرار: لا اعتماد؛ الجدولة عبر `foundation.tasks` + DurableRunner + JobStore

**الواقع على main:**
- `veio_background_jobs.py` + JobStore SQLite مع checkpoints واستعادة صريحة (دمج المرحلة 3 من الخريطة الرئيسية).
- بروتوكول الاستعادة الصريح في DurableRunner: المهام المعلقة تتحول `interrupted` ولا تُستأنف تلقائيًا — **بدل** سياسة missed-run الضمنية في APScheduler؛ وهذه مطابقة لقاعدة خطة الدمج «لا تعاود تنفيذ عملية خارجية حساسة تلقائيًا».
- الجدولة الدورية عبر `proactive_engine.py` (croniter اختياري) وفق نمط OpenEidon الموثق (GITHUB_COMPONENTS_ADOPTED §9).

**القرار:** لا تُضاف `apscheduler` كاعتمادية: المتطلبات (persistence، one-time/cron، حدود توازٍ، إيقاف/استئناف) مغطاة بتنفيذ أصلي يحترم بوابة الصلاحيات والإيقاف اليدوي، بينما مصالحة APScheduler التلقائية للمهام الفائتة تخالف مبدأ «تأكد من الحالة السابقة أولًا».

**المتبقي:** واجهة Scheduler UI كاملة على TaskBoard (الدفعة 12 من الخطة) قبل اعتبار التجربة مكتملة للمستخدم.

---

## قاعدة عامة
هذه السجلات قرارات توثيق. لا بند منها ينتقل إلى `verified` إلا بتشغيل حقيقي موثق على جهاز Windows المستهدف (8GB RAM) وفق سياسة الصدق في `docs/research/OSS_ADOPTION_NEEDS_SETUP_2026-12-11_AR.md`.
