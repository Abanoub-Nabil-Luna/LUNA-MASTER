# PHASE 2 CLOSURE — مصفوفة التغطية والفجوات (تحديث 2026-12-05)

> الغرض: إثبات تغطية مجالات بحث المرحلة الثانية مجالًا-مجالًا، وسدّ الفجوات الرقيقة فعليًا، وإعلان ما بقي مفتوحًا بصدق.
> هذه الوثيقة **تُحيل** إلى الأدلة ولا تكررها. المصادر الجديدة (S57–S59) من جلسة بحث حي بتاريخ 2026-12-05 (بحث + استرجاع مقتطفات) — نفس قواعد `SOURCE_REGISTER.md`.

## 1. تغطية فئات المنافسين العشر

| الفئة | مغطاة بـ | الحالة |
|---|---|---|
| المساعدات العامة | ChatGPT، Claude، Gemini، Copilot، Grok — `COMPETITOR_EVOLUTION_MASTER.md` + `PRODUCT_TIMELINES.md` | مغطاة |
| Coding Agents | Devin، Cursor، Codex — نفس الوثائق + `STRENGTHS_WEAKNESSES_AND_LIMITATIONS.md` | مغطاة |
| Computer Use | ChatGPT agent، Claude computer toolset، Gemini Computer Use (S05/S06/S15) | مغطاة |
| Agent Platforms | Manus، Genspark | مغطاة (معمارياً INSUFFICIENT EVIDENCE — مفصح) |
| الصوت المباشر | ElevenLabs، OpenAI Realtime + Live API (S12/S13/S19/S23) | مغطاة |
| البحث العميق | Perplexity Comet + Gemini Deep Research (S14/S25/S26) | مغطاة |
| الذاكرة | كقدرة عبر المنتجات (`CAPABILITY_EVOLUTION_MATRIX.md` §الذاكرة الطبقية 1.4) | مغطاة كقدرة — **لا منتج مخصص (Mem0/Letta) كمسح مستقل** ← فجوة معلنة صغيرة، أثرها منخفض (القدرة موثقة) |
| الأتمتة | Copilot/Manus ضمنيًا؛ لا مسح منصات أتمتة مستقل (Zapier/Power Automate) | **جزئية** ← مغلقة جزئيًا أدناه (§4) بوسم NEEDS INVESTIGATION حيث ينطبق |
| الإنتاجية | Notion AI | مغطاة |
| التصميم والإبداع | Figma AI | مغطاة |

**النتيجة:** 8/10 كاملة، 2 جزئية بمفارنة صادقة. التغطية الكمية: 14/14 منتجًا بالثلاثية (زمن/قدرات/قوة-ضعف) — `COMPETITOR_RESEARCH_STATUS.md`.

## 2. تغطية المجالات التقنية الـ14

| المجال | الدليل | الحالة |
|---|---|---|
| Cloud Models | `TECHNOLOGY_AND_ARCHITECTURE_LANDSCAPE.md` §2.1 (S02/S11/S21) | مغطى |
| Local Models | §2.2 (Windows AI Foundry/NPU، TTS محلي لم يجتز) | مغطى |
| Hybrid | §2.3 + `COMPETITOR_EVOLUTION_MASTER.md` §3.5 | مغطى |
| ASR/TTS | §4 (أدلة عربية مصرية؛ Sada vs faster-whisper) | مغطى |
| Embeddings | §3 (gemini-embedding-2 GA، text-embedding-3-small، `loky_embeddings.py`) | مغطى |
| Retrieval | §3 (HybridRetriever lexical+dense+RRF، سقوط lexical) | مغطى |
| Vector Search | §3 (pgvector/Qdrant/FAISS = DEFER مبرر) | مغطى |
| MCP | §5 (S08) + قاعدة «مهارات كخوادم MCP» | مغطى |
| Agent Skills | §5 (S07 — AAIF/Linux Foundation) | مغطى |
| Windows Integration | §6 (Agent Runtime + MCP أصلي، UIA مقابل screenshot-loop) | مغطى |
| Browser Automation | §6 (UIA/screenshot) + Comet كمنتج (S25/S26) | **رقيق تقنيًا** ← سُدّ أدناه (§4.3 — Playwright/MCP، S59) |
| Computer Use | §6 (S05/S06/S15) | مغطى |
| Security Sandboxing | §8 (توسيع gates) + ملاحظات معمارية 1.6 | **رقيق** ← سُدّ أدناه (§4.2 — Windows Sandbox/AppContainer، S58) |
| Task Orchestration | §5 (LangGraph/AutoGen/الأطر الداخلية) + observations §1.1 | مغطى |
| Evaluation Systems | «معايير التقييم الثلاثة عشر» لاختيار الخيارات فقط | **رقيق كنظام Evals** ← سُدّ أدناه (§4.1 — OpenAI Evals وLLM-as-judge، S57) |

**النتيجة:** 11/14 مغطاة بالكامل قبل هذا التحديث؛ 3 رقيقة سُدّت الآن بمصادر حية مؤرخة (§4).

## 3. تغطية سيناريوهات الاستخدام

- **جديدة:** `USE_CASE_CATALOG.md` — 14 سيناريو × (المشكلة/المستخدم/الهدف/الخطوات/القدرات بمعرفات VEIO حقيقية/الاعتماديات/المخاطر/معيار النجاح) + حالة LUNA الفعلية من مصفوفة التتبع. كانت الفجوة المفتوحة الوحيدة «بند C» من متطلبات المرحلة — مغلقة.

## 4. سد الفجوات الرقيقة الثلاث (بمصادر جلسة 2026-12-05)

### 4.1 أنظمة التقييم (Evaluation Systems)

- **ما وُجد حيًّا:** إطار OpenAI Evals الرسمي (`https://github.com/openai/evals` — S57) يوفر سجل Evals جاهز + كتابة evals مخصصة، وتشغيلها صار متاحًا من لوحة OpenAI Dashboard؛ نمط **model-graded (LLM-as-a-judge)** موثق للمهام غير القابلة للمطابقة الحرفية (تلخيص/نبرة/تفكير متعدد الخطوات) مقابل الدقيق (deterministic exact-match) — دليل ثانوي حديث (مارس 2026) يصف الانتقال من اختبارات ثابتة إلى تحقق مستمر.
- **الدلالة لـVEIO/LUNA:** معايير المرحلة الـ13 تصلح «لسينّ الاختيار»، بينما **بوابة جودة المنتج** تحتاج Evals مخصصة (عربية مصرية: ASR WER، TTS استماع أعمى، جودة إجابة، دقة استرجاع) تعمل قبل أي إعلان جودة — يتقاطع مع UC-01/02/03.
- **الوسم:** `TRANSFERABLE — رسمي (S57)`؛ القرار المعماري (أي إطار يُعتمد) يُتخذ في Phase 4 على أساس تجربة فعلية، لا هنا.

### 4.2 عزل الأمان على Windows (Security Sandboxing Options)

- **ما وُجد حيًّا:** توثيق Microsoft الرسمي لـ**Windows Sandbox** (`https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/` — S58): بيئة سطح مكتب معزولة خفيفة، افتراضية عتادية لعزل النواة، نظيفة كل تشغيل، إمكانية تعطيل الشبكة وتوصيل مجلد للقراءة فقط لتشغيل غير موثوق. وطبقة **AppContainer Isolation** كحد أمان إضافي (Protected Client).
- **الدلالة:** بنية `luna_gate` + الصلاحيات المركزية تحكم **ما يُسمح**، بينما العزل يحد **ما يمكن أن يُلحق ضررًا** — طبقتان متكاملتان لا بديلتين. خيارات التشديد التدريجي مرتبة: (أ) بقاء الوضع الحالي (بوابة عند نقطة التنفيذ — منفَّذ) → (ب) تشغيل المهام عالية الخطورة داخل Windows Sandbox → (ج) AppContainer/معدودات مقيدة للعمليات الفرعية.
- **الوسم:** `OFFICIAL — DATED (S58)`؛ **لا يُنفَّذ أي عزل في هذه المرحلة** (توثيق خيارات فقط — أي تنفيذ = تغيير سلوك إنتاج يتطلب قرار مالك).

### 4.3 أتمتة المتصفح كتقنية (لا كمنتج)

- **ما وُجد حيًّا:** Playwright الرسمي (`https://github.com/microsoft/playwright` — S59) لأتمتة Chromium/Firefox/WebKit بواجهة واحدة، و**Playwright MCP** (`https://playwright.dev/docs/getting-started-mcp`) الذي يقدم المتصفح كخادم MCP — يتقاطع مباشرة مع قرار «مهارات VEIO كخوادم MCP» (§5 من مسح التقنيات).
- **الدلالة:** لمسار «تحكم متصفح موثوق» في VEIO: UIA للنوافذ المحلية → Playwright MCP للمتصفح → screenshot-loop كحل أخير. تُثبت الجداول الحالية أن LUNA تستخدم webbrowser/web-intelligence — التوسع قرار Phase 4.
- **الوسم:** `OFFICIAL — DATED (S59)`.

## 5. تحديث سجل المصادر

أُضيفت للسجل (جلسة 2026-12-05): **S57** OpenAI Evals (رسمي) — **S58** Windows Sandbox/AppContainer (رسمي) — **S59** Playwright + Playwright MCP (رسمي). التفاصيل والوسوم في `SOURCE_REGISTER.md` §مصادر الإغلاق.

## 6. الفجوات المتبقية المعلنة (لا تُخفى)

| # | الفجوة | لماذا لم تُغلق هنا | مسار الإغلاق |
|---|---|---|---|
| 1 | تحقق حي بمتصفح من صفحات الميزات 2025-2026 لكل منتج | خارج قدرة الجلسة الحالية جزئيًا (تم التحقق الحي فقط لـS57–S59) | جولة تحقق قبل تحويل أي بند لخارطة |
| 2 | مسح منتجات ذاكرة مخصصة (Mem0/Letta) | أثر منخفض — القدرة موثقة عبر الفئة | إضافة عند الحاجة الفعلية للتصميم |
| 3 | منصات الأتمتة المستقلة | أولوية أدنى من المذكورة | نفس المسار |
| 4 | أرقام أسعار/أداء مقارنة لحظية | لا تُدرج بلا مصدر محدث وقت القرار | وقت قرار المزود في Phase 4 |
| 5 | اختبار يدوي للمنتجات التجارية | بيئة البحث = قراءة لا استخدام | يبقى قيدًا منهجيًا معلنًا |

## 7. جسور إلى Phase 3 (توصيات مُعلَّلة لا قرارات)

1. **نواة MVP من كتالوج الاستخدام:** UC-01/03/05/07/10 (كلها «موجود-مُختبَر») — أقل منتج متسق قابل للإطلاق بأمان.
2. **القدرات المُقصاة من النطاق الفوري:** UC-13 (وصول) وUC-14 (موسوعة) — منتجات جديدة تحتاج قرار رؤية من المالك.
3. **قفل تقني مرشح** (لا يُحسم هنا): MCP كسجل مهارات، HybridRetriever كما هو، بنية gates + عزل تدريجي لاحق، Evals عربية قبل أي ادعاء جودة.
4. **قرارات المالك المؤثرة على الـPRD:** D-05 (سياسة البيانات)، D-06 (مزودون/Windows MCP/احتفاظ)، وقرار توحيد طبقتي Foundation (فجوة Phase 1 الموثقة).
