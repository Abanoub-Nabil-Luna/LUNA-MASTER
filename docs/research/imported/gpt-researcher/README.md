# GPT Researcher — مرجع البحث العميق

**المصدر:** https://github.com/assafelovic/gpt-researcher  
**الترخيص:** Apache-2.0 — ملف الترخيص الأصلي محفوظ في `LICENSE`.  
**التثبيت:** commit `38bfe6814ef48dd9b8787b5f851a3c18236848ef`.

## لماذا حُفظ؟

يقدم المشروع نمط Research Planner → Parallel Researchers → Evidence/Context Filter → Writer/Publisher، مع استكشاف تكراري للموضوع وتوليد تقرير موثق. هذه أفكار مناسبة لتطوير بحث VEIO متعدد المراحل.

## المقتطفات المحفوظة

- `source/gpt_researcher/agent.py` — منسق البحث الرئيسي.
- `source/gpt_researcher/actions/query_processing.py` — تطبيع ومعالجة أسئلة البحث.
- `source/gpt_researcher/actions/report_generation.py` — إنشاء التقرير.
- `source/gpt_researcher/context/jev_filter.py` — ترشيح السياق والأدلة.
- `source/multi_agents/ag2/agents/orchestrator.py` — تنسيق أدوار البحث المتعددة.
- `source/docs/docs/gpt-researcher/gptr/deep_research.md` — شرح نمط البحث المتعمق.

## قرار VEIO

مرجع قراءة فقط، وليس Runtime أو اعتماداً جديداً. لا نضيف خدمات مدفوعة أو مفاتيح بحث جديدة بسبب هذه اللقطة. تُعاد صياغة المراحل المفيدة داخل Web Intelligence وOrchestrator الموجودين في VEIO، مع ميزانية طلبات، وبوابة network، وروابط مصادر حقيقية، وتاريخ نشر/حدث، ومعالجة prompt injection، ومراجعة للتعارضات. لا تُعلن LUNA إكمال البحث إلا بعد فحص كفاية المصادر.
