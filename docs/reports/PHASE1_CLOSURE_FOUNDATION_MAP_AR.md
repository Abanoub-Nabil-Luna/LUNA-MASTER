# إغلاق المرحلة الأولى — خريطة المكونات وأدلة ربط الأساس (Foundation)

> الحالة: CLOSURE REPORT — مبني على فحص فعلي للكود في هذا المستودع، لا على تقارير سابقة.
> الفرع: `feature/phase1-central-gating-d01-d04` — PR مسودة: #56 (غير مدمج، لا يُدمج دون موافقة المالك).
> التاريخ: 2026-12-05. بيئة الفحص: Windows 10 (19045.7807)، Python 3.14.10، pytest 9.2.0.

---

## 1. الخلاصة التنفيذية

1. **طبقتا أساس (Foundation) في المستودع — موثّقتان بدقة:**
   - **واجهة التشغيل الفعلية** `modules/core/loky_foundation.py` (`LOKYFoundation`): مكتفية بذاتها (EventBus، TaskOrchestrator، ActionToolRegistry، SecurityPolicy، AtomicJSONStore) وهي التي يُقلع بها التطبيق (`main.py:88`).
   - **مكتبة مشتركة نقية** `modules/foundation/` (عقود/سجل/أحداث/مهام/صلاحيات/سجلات/إعدادات): تُستهلك إنتاجيًا عبر `permissions` (7 وحدات إنتاجية) و`logging_setup` (2)، وبقية وحداتها مستهلكة عبر `modules/integration/bootstrap.py` + الاختبارات.
2. **إغلاق أمان D-01…D-04 منفَّذ ومُختبَر** — 27 اختبارًا سلوكيًا جديدًا على الكود الحقيقي؛ المجموعة الكاملة **1133/1133 PASS** محليًا.
3. **فجوات موثّقة بأمانة** (لا مخفية): `tasks`/`config`/`db_migrations` في `modules/foundation/` غير مربوطة بالتشغيل الفعلي (اختبارات فقط)، و`bootstrap.py` غير مستدعى من `main.py`، والتحقق اليدوي على Windows لـ TOCTOU/Symlink لم يُنفَّذ، ونتائج CI على هذا الفرع غير قابلة للقراءة من البيئة الحالية.

---

## 2. خريطة المكونات والاعتماديات (كما هي فعليًا)

### 2.1 سلسلة الإقلاع الحرجة في `main.py`

| الخطوة | الدليل (ملف:سطر) | الوظيفة |
|---|---|---|
| استيراد الواجهة | `main.py:88` `from loky_foundation import LOKYFoundation, AutonomyPolicy` | أساس التشغيل الفعلي |
| جسر الصلاحيات | `main.py:279` `from modules.integration.permissions_bridge import make_central_sync_callback` | مزامنة قرارات واجهة المستخدم مع البوابة المركزية |
| تهيئة البوابة المركزية | `main.py:278-302` `import luna_gate` ثم `_luna_gate.configure(_EXECUTION_GATE)` | البوابة المركزية fail-closed؛ عند فشل التهيئة: `_EXECUTION_GATE = None` (main.py:304) فيُرفض كل أصل-وكيل حساس داخل `luna_gate` |
| نشر الأحداث | `main.py:306-314` `_publish_foundation_event` (+ استدعاءات في 4476/4481/4543) | `message.completed` / `memory.updated` / `message.failed` |
| جسر أحداث الواجهة | `main.py:1837-1848` `_FOUNDATION_BRIDGE.event_received.connect(...)` | تمرير أحداث الأساس إلى Qt (مع تسجيل فشل التهيئة دون انهيار) |
| أوامر ذاكرة حقيقية | `main.py:6218-6473` `FOUNDATION.memory.add/search` + تدقيق `foundation_memory_added` | استخدام فعلي من أوامر الدردشة، ليس مثالًا |
| الإيقاف | `main.py:7131-7135` `_luna_gate.configure(None)` بعد إطفاء التكاملات | بعد الإيقاف: fail-closed |
| بدء مُدقَّق | `main.py:7778-7784` `application_start` + حالة `app_foundation` | إثبات إقلاع مُدقَّق |

### 2.2 استهلاك `modules/foundation/*` (فحص grep شامل: modules/ + main.py + tests/)

| الوحدة | مستهلكو إنتاج | مستهلكو اختبار | الحالة الفعلية |
|---|---|---|---|
| `permissions` | `luna_gate.py`, `computer_control.py`, `loky_computer_agent.py`, `lok_partial_features.py`, `loky_control_sessions.py`, `loky_pc_remote.py`, `modules/integration/{bootstrap,gates}.py` (8 ملفات) | `test_foundation_security_infra.py` وغيره | **مربوطة إنتاجيًا** — قلب البوابة المركزية |
| `logging_setup` | `modules/integration/bootstrap.py`, `modules/integration/gates.py` | `test_foundation_hardening.py`, `test_foundation_security_infra.py` | **مربوطة عبر integration** |
| `contracts` | `modules/integration/bootstrap.py` | `test_foundation_contracts.py`, `test_foundation_hardening.py`, `test_foundation_security_infra.py` | مكتبة + bootstrap (غير مستدعى من main) |
| `registry` | `modules/integration/bootstrap.py` | `test_foundation_contracts.py`, `test_foundation_hardening.py` | مكتبة + bootstrap |
| `events` | `modules/integration/bootstrap.py` | `test_foundation_events_tasks.py`, `test_integration_bootstrap.py`, `test_post_merge_repair.py` | مكتبة + bootstrap |
| `tasks` | — لا أحد إنتاجيًا | `test_foundation_events_tasks.py`, `test_foundation_hardening.py` | **غير مربوطة بالتشغيل** (المكافئ الوظيفي يعمل عبر TaskOrchestrator في الواجهة `loky_foundation.py:322-562` بمخزن `lok_data/foundation/tasks.json` واسترداد المهام العالقة `recover_stale_tasks`) |
| `config` | — لا أحد إنتاجيًا | `test_foundation_security_infra.py` | **غير مربوطة بالتشغيل** |
| `db_migrations` | — لا أحد | `test_foundation_security_infra.py` | **غير مربوطة** — موثّق داخل `modules/foundation/__init__.py` نفسه: «للاستخدام المستقبلي — غير مثبت في التطبيق بعد» |
| `examples.py` | `modules/foundation/examples.py` ذاته | `test_foundation_security_infra.py` | أمثلة تعليمية **عمدًا** — ليست جزءًا التشغيل |

### 2.3 سلسلة القرار الأمني (من الحدث إلى الرفض)

`أمر مستخدم/وكيل` → `luna_gate.require(permission, description, origin)` (`modules/core/luna_gate.py`)
→ إن لا بوابة: أصل-وكيل = **رفض**، أصل-مستخدم = مرور انتقالي + **تحذير لمرة واحدة** (`_warn_user_pass_once` — إغلاق D-04)
→ مع بوابة: `modules/foundation/permissions.py` (موافقات حية قابلة للإبطال/الانتهاء/التبطيل + إيقاف طارئ + سجل تدقيق)
→ نقاط التنفيذ المُبوَّبة: `loky_computer_agent._gate_input` (D-01)، `computer_control._central_user_gate` (D-03)، `lok_partial_features` fs_write (D-03)، `loky_control_sessions`، `loky_pc_remote`.

---

## 3. نتائج التحقق (أدلة قابلة لإعادة التشغيل)

| الفحص | الأمر | النتيجة |
|---|---|---|
| المجموعة الكاملة | `python -m pytest -q` من جذر المستودع | **1133/1133 PASS** (قبل الدفع؛ شاملة 27 اختبار الأمان الجديدة) |
| اختبارات الأمان الجديدة | `python -m pytest tests/test_central_gating_phase1.py -q` | 27 PASS |
| مصفوفة التتبع | `python tools/build_feature_matrix.py` | 237 عنصرًا، الاختبار الجديد أُدرج دليلًا لثلاث قدرات |
| مطابقة ما دُفع بما اختُبر | إعادة جلب الملفات الخمسة من الفرع ومقارنتها نصيًا | تطابق تام + 16 مؤشر تعديل مؤكَّد |

### الالتزامات (commits) على الفرع

1. `security: implement owner decisions D-01..D-04 behind the central execution gate` — 4 وحدات + ملف الاختبارات.
2. `docs: regenerate traceability matrix; record D-01..D-04 execution evidence` — المصفوفة + الملخص + وثيقتا القرارات والتدقيق.
3. هذا التقرير.

---

## 4. البناء والتشغيل على Windows — الحالة الصادقة

- **آخر بناء موثّق على main:** CI run 46418472261 ناجح، PyInstaller اكتمل، Artifact Windows (id 15377503524، ~245MB، ينتهي 2026-12-14) — المصدر: `docs/project/PROJECT_STATUS_AR.md` (قبل تغييرات هذا الفرع).
- **على هذا الفرع:** لم يُشغَّل بناء PyInstaller محليًا في هذه الدورة؛ التغييرات الأربعة لا تمس أي ملف بناء أو اعتمادية (تعديلات نقية على 4 وحدات + اختبارات + توثيق)، والمجموعة الكاملة تمر. **نتيجة CI على الفرع نفسه غير قابلة للقراءة من بيئة العمل الحالية** (قيود وصول API) — تُحدَّث هذه الفقرة فور توفرها ولا تُدّعى نجاح قبلها.
- **لم يُنفَّذ بعد:** اختبار يدوي على جهاز Windows فعلي لسلوك TOCTOU/Symlink في عمليات الملفات، وسلوك البوابة تحت حمل حقيقي — موثّقة كفجوات مفتوحة في `SECURITY_EXECUTION_PATH_AUDIT.md`.

---

## 5. فجوات مفتوحة (لا عناصر مخفية)

| # | الفجوة | الأثر | المسار للإغلاق |
|---|---|---|---|
| 1 | `modules/foundation/tasks.py` و`config.py` غير مربوطتين بالتشغيل (اختبارات فقط) | ازدواجية وظيفية مع الواجهة `loky_foundation` | قرار مالك: توحيد على طبقة واحدة أو توصيل المكتبة (عمل تنفيذي لاحق) |
| 2 | `modules/integration/bootstrap.py` غير مستدعى من `main.py` | عقود/سجل/أحداث بلا استهلاك تشغيلي مباشر | قرار مالك (مرتبط بـ#1) |
| 3 | TOCTOU/Symlink وأثر البوابة تحت الحمل — بلا تحقق يدوي على أجهزة حقيقية | ادعاء أمان جزئي فقط | جلسة تحقق يدوية موثقة على Windows |
| 4 | CI على الفرع غير مقروء من البيئة الحالية | لا شاهد نجاح خارجي بعد | مراجعة صف Checks للـPR #56 يدويًا |
| 5 | الهجرة الكاملة من `shell=True` (D-02) مرحلة 1 فقط | مسار `command` القائم ما يزال موجودًا (بوّابًا وحظرًا) | استكمال الهجرة وفق التفويض المسجل |

---

## 6. قرارات المالك — الحالة

- **D-01، D-03:** منفَّذان وفق موافقة المالك المسجلة (لا قرار جديد هنا).
- **D-02، D-04:** نُفِّذ ما فُوِّض (هجرة مرحلة 1 / سلوك انتقالي + تحذير)؛ التفاصيل في `OWNER_DECISIONS_D01_D04.md`.
- **لا موافقة مالك جديدة صدرت من هذه الدورة** — وثيقة القرارات تبقى المرجع.

---

## تحديث 2026-12-05 (ثانٍ) — فجوة #3 أُغلقت بالتنفيذ

فجوة «TOCTOU/Symlink بلا تحقق يدوي على أجهزة حقيقية» أُغلقت فعليًا: جلسة تحقق على هذا الجهاز (Windows 10 Pro 19045، Python 3.14.10) بملف `tests/test_windows_device_validation.py` — **13/13 PASS، بلا SKIP** (إنشاء symlinks حقيقي نجح)، والمجموعة الكاملة بعدها **1146/1146 PASS**. التفاصيل في `SECURITY_EXECUTION_PATH_AUDIT.md` §تحقق جهاز حقيقي. الفجوة #3 من الجدول أعلاه: **مغلقة**. المتبقي: نتائج CI على الفرع (قيود بيئة) + حِمل واقعي مطوَّل (اختياري).
