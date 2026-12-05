# مراجعة المصادر الإضافية ونقل القدرات إلى LUNA-MASTER
**التاريخ:** 5 ديسمبر 2026  
**الفرع:** \`main\`

## النتيجة الجديدة المنقولة: Aider RepoMap

المصدر المرجعي: [Aider RepoMap](https://github.com/Aider-AI/aider/blob/main/aider/repomap.py).

تمت مراجعة ملف RepoMap؛ يعتمد على Tree-sitter وgrep_ast وPygments وdiskcache وخوارزمية ترتيب الرموز حسب الإشارات والارتباطات بين الملفات. إضافة هذه المجموعة كاملة إلى LUNA ستضيف اعتماديات ثقيلة وتداخلًا مع أدوات الملفات الموجودة.

بدلًا من نسخ ملف Aider، نُفّذ محرك أصلي ببايثون القياسي:

- \`modules/core/loky_project_map.py\`
- \`tests/test_loky_project_map.py\`
- ربط الأداة \`project_symbol_map\` داخل \`main.py\`

المحرك يستخدم AST لقراءة بنية ملفات Python دون استيرادها أو تنفيذها، ويعرض الدوال والكلاسات والـmethods والاستيرادات، ويرتب الملفات وفق الرموز المستخدمة من ملفات أخرى. يستبعد \`third_party\` ومجلدات البناء والبيانات والبيئات الافتراضية، ويضع حدودًا لعدد الملفات والحجم والمخرجات، ويرفض مسارات الخروج والروابط الرمزية.

هذه إعادة تنفيذ للفكرة وليست نسخًا حرفيًا من كود Aider.

## Pipecat وLiveKit: لا حاجة لإطار صوت ثانٍ

المراجع:
- [Pipecat](https://github.com/pipecat-ai/pipecat) — BSD-2-Clause.
- [LiveKit Agents](https://github.com/livekit/agents) — Apache-2.0.

تقدم المشاريع إدارة تدفق إطارات الصوت، VAD، turn detection، streaming STT/TTS، ومعالجة المقاطعات في جلسات متعددة الوسائط. لكن مراجعة Runtime الحالي في LUNA أظهرت وجود:

- \`ContinuousVoiceWorker\` والاستماع المستمر مع pause/resume.
- \`UtteranceSegmenter\` وتسجيل الجملة حتى الصمت، مع faster-whisper وVAD.
- \`SpeechInterruptMonitor\` لمراقبة الكلام أثناء تشغيل TTS وإيقاف الرد عند المقاطعة.
- \`TTSWorker\` مع إلغاء الطلبات القديمة وإيقافها.
- دورة حياة للصوت وكلمة التنشيط وإغلاق آمن للعاملين.

نقل Pipecat أو LiveKit كاملًا سيضيف إطارًا async/transport جديدًا ويكرر الميكروفون وVAD وSTT وTTS وإدارة المقاطعات. واجهات LiveKit مبنية أيضًا على RTC/session abstractions، بينما LUNA تطبيق سطح مكتب محلي. لذلك أبقينا الملفات المستوردة تحت \`docs/research/imported/\` للرجوع إليها ولم نربطها بمحرك الصوت.

## LangGraph: الميزة المقارنة موجودة أصلًا في LUNA

المصدر: [LangGraph](https://github.com/langchain-ai/langgraph) — MIT.

LangGraph يركز على durable execution، checkpoints، واستئناف الرسوم متعددة الخطوات. بعد مراجعة:
- \`modules/core/loky_foundation.py\`
- \`TaskOrchestrator\`
- \`AtomicJSONStore\`
- \`recover_stale_tasks()\`
- \`SecurityPolicy\` و\`AutonomyPolicy\`

تأكد أن LUNA تحفظ DAG المهام وخطواتها محليًا، وتعيد حالات \`running\` إلى \`pending\` بعد الانهيار، وتخزن طلبات الموافقة، وتمنع تشغيل معالجات غير مسجلة. هذا يغطي جوهر الاستمرارية المطلوب دون إدخال Pregel/Graph runtime آخر.

المصدر المستورد يبقى مرجعًا لدراسة branching أو subgraphs مستقبلًا، وليس حاجة لنقل Runtime الآن.

## Letta: لم تصل ملفات تشغيلية قابلة للدمج

المصدر: [Letta](https://github.com/letta-ai/letta-code) — صفحة README المستوردة تحمل Apache-2.0.

الدفعة الموجودة في LUNA تتضمن README وLICENSE فقط، وتوضح أن المصدر النشط الحالي هو \`letta-ai/letta-code\`، وأن فرع الأرشيف يحتوي API قديمًا. لذلك لا يوجد في هذه الدفعة محرك أو ملفات Runtime يمكن نقلها.

مقارنةً بذلك، LUNA لديها بالفعل:
- ذاكرة semantic/episodic/procedural/user/project.
- بحث معجمي/تقريبي.
- embeddings وHybridRetriever اختياري.
- ذاكرة محادثة تسترجع الرسائل القديمة ذات الصلة.
- حماية لتصفية الأسرار.

لا أوصي بإضافة MemGPT/Letta Runtime إلى جانب هذه الأنظمة قبل إثبات فجوة بعينها في إدارة الذاكرة.

## Browser-Use: مرجع فقط

المصدر: [Browser-Use](https://github.com/browser-use/browser-use) — MIT.

الدفعات المستوردة تتضمن Agent Loop وBrowser Harness وواجهات Auth/Cloud. حلقة الوكيل تستعمل Python REPL دائمًا لتنفيذ كود يكتبه النموذج؛ هذه ليست بيئة عزل آمنة ويمكن أن تصل إلى ملفات وبيئة عملية المضيف. كما أن النسخة المفحوصة تحتوي تكاملات telemetry وCloud Auth واعتماديات كثيرة.

LUNA لديها بالفعل وكيل متصفح خاص بها:
- بروفايل Chromium مستقل عن Chrome الشخصي.
- فحص URL وطلبات HTTP(S) واعتراض WebSocket.
- حظر Service Workers في جلسة المتصفح.
- كل فتح/فحص/ضغط/كتابة يمر بموافقة LUNA.
- رفع الملفات والتنزيلات وحقول الأسرار غير متاحة في الأدوات الحالية.

لا نضيف REPL أو Cloud Auth أو Telemetry أو Browser Harness إلى Runtime.

## حالة النقل والتوصيات

| المصدر | القرار |
|---|---|
| Aider RepoMap | نُفذت خريطة رموز AST أصلية وربطت بأدوات المشروع |
| Pipecat | مرجع لتطوير latency/streaming مستقبلًا، لا إطار صوت موازٍ |
| LiveKit Agents | مرجع turn detection وRTC، لا جلسة RTC جديدة داخل Desktop LUNA |
| LangGraph | لا نقل؛ TaskOrchestrator المحلي يوفر DAG دائمًا واستردادًا بعد الانهيار |
| Letta | لا نقل؛ الملفات المستوردة README/LICENSE فقط، وذاكرة LUNA تغطي الأنواع الأساسية |
| Browser-Use | لا نقل Runtime؛ وكيل LUNA الحالي أضيق وأكثر ملاءمة للصلاحيات المحلية |

## حدود التحقق

- أضيفت اختبارات مخصصة لـ \`loky_project_map\` تشمل cross-file ranking، منع التنفيذ، منع المسارات الخطرة، الاستثناءات، والحدود.
- يلزم انتظار نتيجة Windows CI على آخر commit. لا نسجل نجاحًا نهائيًا قبل اجتياز مجموعة الاختبارات الفعلية.
- لا توجد تبعيات جديدة لازمة لخريطة الرموز؛ تستخدم مكتبة AST القياسية في Python.
