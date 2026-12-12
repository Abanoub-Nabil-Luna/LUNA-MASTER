# تقرير المرحلة الثالثة — الدفعة 1: استخراج العمال (Workers) من main.py

**الفرع:** `vibe/phase3-workers-extraction` (منشأ من `origin/main`)
**التاريخ:** 2026-12-14
**النطاق:** البند 1.1 من الخطة (تقسيم المسؤوليات) — الخطوة الأولى: استخراج عمليات QThread إلى حزمة `modules/workers/`.

---

## 1. ما تم تنفيذه

### 1.1 الحزمة الجديدة `modules/workers/`

- **`modules/workers/background.py`** (~1319 سطرًا): 17 عامل QThread منقولون **حرفيًا** من main.py (الأسطر 945–2184 على origin/main)، مع `_format_council_result` الدالة المساعدة المرتبطة بهم:
  - `AccuracyLearnerWorker`, `AgentTaskWorker`, `AutoPilotWorker`, `ControlDiagnosisWorker`, `ControlReplayWorker`, `CouncilDebateWorker`, `DeepResearchWorker`, `DocumentWorker`, `FailureLearnerWorker`, `ImageWorker`, `MediaStudyWorker`, `ProofreadWorker`, `SelfImprovementWorker`, `SpeechWorker`, `TranslateWorker`, `TTSWorker`, `WhisperWorker`.
  - `ControlHud` **بقي في main.py** عمدًا: هو عنصر واجهة (QWidget) وليس عاملًا، وسينتقل مع دفعة الواجهات.
  - يشمل أيضًا `whisper_model = None` (كاش ميت كان داخل الكتلة — بقي كما هو حرفيًا حفاظًا على السلوك).

- **عقد الربط الصارم:** رأس الملف يعرّف `REQUIRED` (58 اسمًا من الخدمات والثوابت التي كان العمال يقرؤونها من نطاق main) + دالة `bind(**services)` ترفض أي اسم ناقص **أو زائد** (يرمي `TypeError`)، و`bound()` للفحص. هذا يمنع صمت أي اعتماد بعد النقل.

- **`modules/workers/__init__.py`**: يعيد تصدير كل الأسماء (17 عاملًا + `_format_council_result` + `bind` + `bound`).

### 1.2 main.py

- انخفض من **11737 إلى 10609 سطرًا** (−1128).
- الكتلة استُبدلت بـ:
  - `from modules.workers.background import (...)`
  - `from modules.workers.background import bind as _bind_worker_services`
  - استدعاء ربط واحد `_bind_worker_services(ACCURACY=..., ...)` (58 سطرًا) أُدرج قبل `sys.exit(app.exec())` مباشرة — أي بعد اكتمال كل تهيئة main، قبل حلقة الأحداث، مطابقًا للتوقيت الأصلي الذي كانت العمال يُعرَّفون فيه بعد كل الخدمات.
- **التحقق الحرفي:** الكود المنقول في `background.py` مطابق نصًا للكتلة الأصلية (تمت المقارنة نصيًا أثناء الاستخراج). لم يتغير أي سلوك أو إشارة أو توقيت.

### 1.3 اختبارات جديدة

- **`tests/test_workers_extraction.py`** (5 اختبارات، كلها تمر):
  1. اكتمال الأسماء والإشارات في `modules/workers/background.py` و`__init__.py`.
  2. عقد `bind` الصارم: يرفض الناقص والزائد، ويقبل المجموعة الكاملة.
  3. مطابقة الاستنساخ بين `__init__.py` و`background.py`.
  4. main.py لا يعرّف عمالًا بعد الآن، ولا يوجد دورية استيراد.
  5. حارس AST: لا إعادة إسناد لأي اسم مربوط بعد الربط في main.py.

### 1.4 تحديث اختبارات عقد المصدر (21 ملفًا)

هذه الاختبارات كانت تتحقق من وجود نص العمال داخل main.py؛ بعد النقل صار العقد: **الجسم في `workers/background.py` والتوصيل في main.py**. التعديل بجميعها نقل المؤشرات إلى مصدر العمال الجديد دون تغيير معنى العقد:

`study_harness.py`, `test_phase5_control.py`, `test_phase3_agents.py`, `test_web_intelligence.py`, `test_phase6_audio.py`, `test_phase6_voice.py`, `test_loky_automatic_mode_integration.py`, `test_phase2_mind.py`, `test_group_three.py`, `test_image_generation_routing.py`, `test_integrations.py`, `test_loky_arabic_alignment.py`, `test_luna_avatar_behavior.py`, `test_egyptian_voice_backends.py`, `test_study_center_plus.py`, `test_agent_task_lifecycle.py`, `test_continuous_voice_source.py`, `test_voice_interruption_source.py`, `test_architecture_guards.py` (إضافة `'workers/background.py'` إلى `GATE_EXEMPT_MODULES` — النقل حرفي ولم يتجاوز البوابة؛ الاعتماد على `LOK` يمر عبر الربط).

---

## 2. الأدوات

- **pyproject.toml:** إضافة `"modules/workers/background.py" = ["F821"]` إلى `[tool.ruff.lint.per-file-ignores]` — أسماء الربط المتأخر (تُحقن عبر `bind`) إيجابيات كاذبة لـF821. **القائمة الجمدة لم تتوسع بعد أي اسم خارج هذا الملف.**

## 3. القياس (قبل/بعد)

| القياس | الأساس (origin/main) | بعد الدفعة 1 |
|---|---|---|
| فشل الاختبارات الكاملة (Linux، مع تجاهل الملفات الأربعة المعطوبة بيئيًا) | 123 | **123 — مطابقة نصًا، صفر فشل جديد** |
| `tests/test_workers_extraction.py` | — | **5/5 تمر** |
| `ruff check .` | يمر | **يمر** |
| `py_compile` لكل ملف معدّل | — | **سليم** |
| أسطر main.py | 11737 | **10609** |

الملفات الأربعة المتجاهلة (`test_local_knowledge_properties`, `test_luna_holographic_control_room`, `test_luna_vrm_renderer`, `test_proactive_engine`) معطوبة بيئيًا في الأساس نفسه (استيراد Qt/numpy) — لا علاقة لها بهذه الدفعة.

## 4. المتبقي في المرحلة 3

- استخراج الواجهات (UI) — منها `ControlHud` — إلى `modules/ui/`.
- استخراج الخدمات (المحادثة، الصوت، الرؤية) تدريجيًا.
- تنظيم `modules/core` إلى مجالات واضحة.
- كل دفعة بنفس الأسلوب: فحص → نقل حرفي → حارس اختبار → قياس مقابل الأساس.

## 5. ما يحتاج تجربة Windows يدوية (§10.3)

- تشغيل التطبيق الفعلي والتأكد أن كل المهام الخلفية (بحث عميق، تحكم، صوت، دراسة، ترجمة، تحسين ذاتي...) تعمل كما قبلها — لا يمكن إثبات ذلك آليًا في هذه البيئة (CI معطل بالفوترة، والتحقق محلي على Linux فقط).
- اختبار نافذة HUD والتحكم بالكمبيوتر على Windows حقيقي.
