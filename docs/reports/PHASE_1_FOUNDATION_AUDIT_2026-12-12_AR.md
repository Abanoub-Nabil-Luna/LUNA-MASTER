# تقرير المرحلة الأولى — تثبيت الأساس والجودة والتدقيق الشامل

> التاريخ: 2026-12-12 · النطاق: إغلاق أساس المشروع قبل إضافة أنظمة جديدة.
> القاعدة الحاكمة: لا حالة «جاهزة» بلا دليل تنفيذ واختبار فعلي؛ كل ما لم يُشغَّل هنا موثَّق صراحةً كغير مُثبت.

## 1. مراجعة بنية المشروع

- المستودع: VEIO (تطبيق سطح مكتب PySide6 بشخصية LUNA). 253 ملف اختبار، 156 وحدة في `modules/core`، 11 مسار وحدات (core/foundation/study/learning/ui/vision/voice/integration/company/avatar3d).
- `main.py` لا يزال 11,729 سطرًا. حارس البنية (`tests/test_architecture_guards.py`، PR #92) يمنع تراكم أجيال جديدة، لكن تقسيم الملف نفسه يبقى دينًا تقنيًا مؤجلًا (انظر §9).
4. **تكامل CAP-background_voice غير مكتمل:** `modules/voice/luna_background_voice.py` محرك معالجة يعتمد على `stream_factory` ودرجات/نصوص محقونة؛ لا ينشئ Vosk Recognizer أو stream بنفسه، ولا يستدعيه `main.py`. التطبيق يستخدم مستمعًا منفصلًا `WakeWordWorker` قائمًا على faster-whisper افتراضيًا أو openWakeWord بنموذج محلي. يلزم محول حقيقي وربط واختبار جهاز قبل إعلان هذا المسار جاهزًا.
- الكتالوجات: هرم مصدر واحد موثق في `data/catalogs/README.md` ويفرضه `tests/test_catalogs_single_source.py` (يمر).

## 2. تعارضات الدمج من مشاريع سابقة (DeepSeek وغيرها) — مُصلحة

| التعارض | الموقع | الإصلاح |
|---|---|---|
| `_parse_github_source` أُضيفت بلا `@staticmethod` رغم استدعائها عبر النسخة | `modules/core/loky_extensions.py` | إعادة الزخرفة — 25 اختبار امتدادات كان فاشلًا |
| `add_mcp_server` يحذف `key_prefix` من القيمة المرجعة خلافًا لعقد الاختبارات | `modules/core/loky_extensions.py` | إرجاع السجل كاملًا (الواجهة تستخدم `label` فقط) |
| رسالة رفض OAuth اختلفت عن regex الاختبار بعد الدمج | `modules/core/loky_extensions.py` | توحيد الرسالة |
| وصف WhatsApp في كتالوج التكاملات تعدّل دون تحديث الاختبار | `tests/test_extensions_manager.py` | تحديث التأكيد للوصف الحالي بنفس المعنى |
| تكرار حرفي لكتلة اختبارين في Tool Registry (أثر دمج) | `tests/test_veio_tool_registry.py` | حذف الكتلة المكررة (البند 4 من المرحلة) |

## 3. إصلاحات جوهرية في التشغيل

1. **بدء التطبيق عند فشل SQLite (البند 5):**
   - `LocalKnowledgeBase.__init__` كان يرفع أي خطأ SQLite فتسقط الواجهة عند الإقلاع. الآن: تلف/قفل قاعدة البيانات → وضع «الفهرس غير متاح» (البحث يعيد قائمة فارغة، الفهرسة ترفع رسالة عربية واضحة)؛ رفض symlink يبقى صريحًا (عقد أمني مُختبر في `tests/test_local_knowledge_properties.py`).
   - `main.py`: إنشاء `AGENT_TASK_LIFECYCLE` أصبح متدهورًا إلى سجل في الذاكرة عند فشل فتح `agent_task_lifecycle.sqlite3`، وإنشاء `KNOWLEDGE` له بدائل هبوط (مجلد بديل ثم كائن خامل).
2. **سجل الوظائف الخلفية (`veio_background_jobs.py`):** الإغلاق `close()` كان يضع `cancel_event` فيتحول كل منتج أنهى عمله طبيعيًا إلى `killed` وضاعَت نتيجته. فُصل المساران بعلم `kill_requested`: الإيقاف الصريح (kill) يبقى `killed`، والإغلاق أثناء إتمام المنتج يسجّل النتيجة الفعلية.
3. **بحث المعرفة المحلي:** المطابقة الاحتياطية كانت بالسلاسل الجزئية فطابت «not» داخل «notes» (إيجابية كاذبة كشفتها اختبارات الخصوصية). أصبحت المطابقة بحدود كلمات.
4. **أداة نسخ MetaPerson:** فحص «لا تُكتب فوق FBX المصدر» كان بعد فحص الامتداد فلم يصل أبدًا — قُلّب الترتيب.

## 4. مراجعة التخزين المحلي (البند 6)

- `save_json` ذري بملف مؤقت فريد وقفل موحّد؛ `load_json` يحفظ نسخة من الملف التالف قبل الرجوع للافتراضي.
- لا حالة تشغيل متتبعة في Git (`lok_data/`, `study_data/`, `self_improvement_data/`) — وحارس CI يمنع ارتدادها.
- SQLite: `chat_sessions.sqlite3` و`agent_task_lifecycle.sqlite3` و`knowledge_index.sqlite3` جميعها متدهورة بأمان عند الفشل (§3).

## 5. GitHub Actions Runners (البند 8) — السبب الجذري مُوثق

كل تشغيلات `main` الحالية تفشل في ~3 ثوانٍ برسالة GitHub:

> «The job was not started because recent account payments have failed or your spending limit needs to be increased. Please check the 'Billing & plans' section in your settings»

هذه مشكلة فوترة الحساب (Spending limit / payment) وليست عطلًا في ملفات الـworkflow. لا يمكن حلها من داخل المستودع؛ المطلوب من المالك: GitHub → Settings → Billing & plans → رفع Spending limit أو تحديث وسيلة الدفع. بعد حلها يجب إعادة تشغيل سلسلة Windows كاملة لتثبيت نتائج هذه المرحلة.

## 6. نتائج الاختبارات (قابلة للإثبات)

| الفحص | النتيجة | البيئة |
|---|---|---|
| `ruff check .` (قواعد الأخطاء E9/F63/F7/F82/F821/F823) | نظيف بالكامل | Linux |
| `pytest` كامل | **2,845 ناجحًا · 31 متخطى · 20 فاشلًا بيئيًا + 3 أخطاء استيراد بيئية** | Linux، بدون root |
| عقود الأفاتار JS (`vitest run src` + `vendor/motion-engine/test`) | **296/296 ناجحًا** (13 ملف src + 8 ملفات MotionEngine) | Node 22 |

التفصيل البيئي للباقي (ليس انحدارًا):
- 19 اختبار `test_windows_native.py`: تشترط `os.name == 'nt'` — مسارها المعتمد هو Windows runner.
- 1 اختبار `test_luna_avatar_rocketbox_asset.py`: يقرأ `LUNA.glb` المولَّد (gitignored، يُبنى في CI). محاولة `prepare:model` محليًا فشلت في تحقق shape-of-morphs داخل هذه البيئة — يحتاج فحصًا على جهاز Windows بعد حل الفوترة.
- 3 أخطاء استيراد (`proactive_engine`, `luna_vrm_renderer`, `luna_holographic_control_room`): PySide6 يحتاج `libglib-2.0` ولا توجد صلاحية root لتثبيتها هنا.

لاحقًا لاختبارات الغلاف الخلفي: 30 تكرارًا لاختبار حد التزامن لكل مالك بعد الإصلاح = 30/30 ناجح.

## 7. ما لا يمكن إثباته من هذه البيئة (البندان 11 و12)

- **بناء Windows وPyInstaller** (`VEIO.spec`, `windows-build.yml`) و**حزمة ZIP + SHA256**: يتطلبان Windows runner — محجوب بالفوترة (§5). لا تُعد الحزمة أو الـexe مثبتَين حتى يمر التشغيل الفعلي ويُدون الـSHA256 من artifact حقيقي.
- **اختبار الجهاز** لقدرات `implemented_needs_device_test`: يبقى كما هو حتى تشغيل Windows.

## 8. مصفوفة التتبع وتدقيق LOKY-160 والقدرات الـ33 (البندان 13 و15 و16)

- أُعيد توليد `FEATURE_TRACEABILITY_MATRIX_AR.json` (237 سجلًا) بعد كل الإصلاحات — اختبار عدم التقادم يمر.
- **تدقيق الـ160 ميزة كتالوج:** كل ميزة من LOKY-001 إلى LOKY-160 لها ملف كود يحتوي معرّفها **وملف اختبار يحتويه** (صفر سجل بلا دليل اختبار). الحالات: 234 `implemented_needs_device_test` + 3 `needs_setup` (hologram/AR، صوت لحظي يحتاج تجهيزًا، مزود يحتاج مفتاحًا) — لا يوجد أي `verified_complete` زائف قبل اختبار الجهاز.
- **القدرات الـ33 التي كانت بلا اختبار مرتبط:** أُنشئ `tests/test_capability_evidence_33.py` (87 اختبارًا): عقد سجل القدرات مقابل `CAPABILITY_STATUS_AR.json` للجميع + سلوك فعلي لكل ما له تنفيذ حقيقي (شخصيات المساعد، الإحاطة، الخصوصية، تعلم التصحيح، السياق، الأصوات، النوافذ، تشخيص الكود، استخراج HTML، بوابة الوسائط، الترجمة offline، مركز الدراسة، التفريغ، التلخيص، الامتحانات والتصحيح، PDF العربي، Fine-Tuning). بعد ذلك: **صفر قدرات بلا دليل اختبار** في المصفوفة.

## 9. النواقص المتبقية (بند 17 — مرتبطة بالسلوك لا بأسماء الملفات)

1. **CI معطّل بالفوترة** — أول أولوية: حل الفوترة ثم إعادة تشغيل `windows-build.yml` كاملًا وتثبيت نتائج هذه المرحلة على Windows.
2. **`LUNA.glb` لا يمر تحقق التحضير في هذه البيئة** («Facial morph targets do not share a valid position layout») — يحتاج إعادة فحص على Windows؛ اختبار عقد النموذج معلق على النتيجة.
3. **`main.py` (11.7k سطر):** الحارس يمنع الزيادة، لكن التفكيك الفعلي (مثلاً: مسار الوسائط والدراسة، مسار الصوت، مسار التحكم) لم يُنفذ — دين معماري معلن.
4. **تكامل CAP-background_voice غير مكتمل:** `modules/voice/luna_background_voice.py` محرك معالجة يعتمد على `stream_factory` ودرجات/نصوص محقونة؛ لا ينشئ Vosk Recognizer أو stream بنفسه، ولا يستدعيه `main.py`. التطبيق يستخدم مستمعًا منفصلًا `WakeWordWorker` قائمًا على faster-whisper افتراضيًا أو openWakeWord بنموذج محلي. يلزم محول حقيقي وربط واختبار جهاز قبل إعلان هذا المسار جاهزًا.
5. **قدرات بلا تنفيذ مستقل** (registry-only): `multi_perspective_reasoning`, `personal_learning_paths`, `user_preferences`, `answer_review`, `project_analysis`, `image_video_analysis`, `suspicious_process_detection`, `sandbox_tests`, `offline_tasks` — دليلها الحالي عقد السجل وسلوك البوابات؛ تنفيذها الوظيفي الفعلي يحتاج قرار مالك.
6. **الاختبارات المتخطاة 31**: معظمها مشروط بمنصة/حزمة اختيارية — قائمة مراجعة عند تشغيل Windows.

## 10. خلاصة بوابة المرحلة

| البند | الحالة |
|---|---|
| أساس مستقر (بنية، تعارضات، SQLite، تخزين) | منجز ومُختبر |
| مصفوفة دقيقة (237 سجلًا، صفر بلا دليل اختبار) | منجزة |
| نتائج اختبار قابلة للإثبات (Python + Ruff + JS) | منجزة على Linux |
| إثبات Windows (بناء، حزمة، SHA256، اختبار جهاز) | محجوب بفوترة GitHub — بانتظار المالك |


## تحديث تدقيقي — 2026-12-16

- **تصحيح اعتماد Vosk:** ملف `requirements-optional.txt` يثبت `vosk>=0.3.45`، وتاريخ إصدار PyPI الرسمي يعرض `0.3.45` بتاريخ 14 ديسمبر 2022 باعتباره أحدث إصدار منشور وقت هذا التحديث. عبارة `vosk>=1.9` في النسخة الأصلية من هذا التقرير كانت خطأً ويجب عدم استخدامها لرفع الحد أو تغيير مصدر الحزمة. <https://pypi.org/project/vosk/>
- **تقليل التنزيلات غير اللازمة:** `sounddevice` موجود في `requirements.txt` الأساسي؛ لا ينبغي توجيه المستخدم إلى تثبيت ملف `requirements-optional.txt` بالكامل لتجربة الصوت، لأنه يحتوي حزمًا اختيارية أخرى لا تخص هذا المسار.
- **حالة الخلفية الصوتية:** `main.py` لا يستدعي `modules/voice/luna_background_voice.py`. هذه الوحدة تستقبل `stream_factory` ودرجات/نصوصًا محقونة، وتتحقق من توفر loaders فقط؛ لا تنشئ recognizer أو stream. المسار الفعلي المستخدم حاليًا هو `WakeWordWorker` في `modules/core/core_voice/lok_wake_word.py`، مع `faster-whisper` افتراضيًا أو `openwakeword` عند توفير نموذج LUNA محلي.
- **بوابة الإكمال:** لا تُصنَّف `CAP-background_voice` كتفعيل فعلي قبل توفير محول stream/model، ربطه بالتطبيق، وإجراء اختبار ميكروفون/Windows حقيقي. اختبارات الوحدة الحالية تغطي آلة الحالات ومعالجة الإطارات باستخدام loaders وstreams وهمية فقط.
- بقية بوابات Windows/CI والبناء و`LUNA.glb` تظل غير مثبتة حتى توفر runner قابل للتشغيل وسجلات/artifacts قابلة للمراجعة.
