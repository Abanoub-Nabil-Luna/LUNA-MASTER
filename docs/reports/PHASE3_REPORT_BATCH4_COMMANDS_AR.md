# تقرير المرحلة 3 — الدفعة 4: استخراج معالجات الأوامر النصية (Command Services)

**الفرع:** `vibe/phase3-bridges-2c756d` (تكملة على نفس PR #156، من `origin/main` @ `e89ef91` + دفعة 3)

## النطاق

نقل **6 معالجات أوامر نصية** من `main.py` إلى `modules/services/commands.py` (أول وحدة في حزمة الخدمات الجديدة)، مع عقد ربط صارم واختبارات عقد، دون أي تغيير سلوكي.

## 1) الدوال المنقولة — تحقق حرفي

| الدالة | المسؤولية | التحقق |
|---|---|---|
| `normalize_arabic_numbers` | توحيد الأرقام العربية في المدخلات | AST ✓ حرفي 100% |
| `handle_reminder_command` | تذكيرات ومؤقتات ومتكررات (RRULE/cron/نصية) | AST ✓ حرفي 100% |
| `handle_daily_memory_command` | تحكم صريح في الذاكرة اليومية والمستمرة | AST ✓ حرفي 100% |
| `handle_provider_status_command` | حالة مزودي النماذج والمفاتيح | AST ✓ حرفي 100% |
| `handle_error_log_command` | عرض سجل الأخطاء | AST ✓ حرفي 100% |
| `handle_memory_command` | حفظ/حذف/عرض ذاكرة LUNA | AST ✓ حرفي 100% |

**عقد الربط:** `bind(**services)` يقبل بالضبط **14 اسمًا**: `BASE_DIR, DAILY_MEMORY, DailyMemoryError, LOK, MEDIA_STUDY, MODEL_ROUTER, PARTIAL_FEATURES, active_session, delete_memory, get_memory_text, proactive, read_error_log, refresh_system_prompt, save_memory` — يرفض الناقص والزائد (نمط العمال/العناصر/الجسور). كل الأسماء تُقرأ وقت تنفيذ الدوال (أول أمر مستخدم) لا وقت التثبيت — الربط المتأخر قبل `app.exec()` مكافئ لنطاق main السابق (نفس حجة دفعة 3 الموثقة).

## 2) ما بقي في main عمدًا (قرار موثق بقواعد الخطة)

- `handle_utility_timer_command` و`handle_extended_feature_command`: تستخدمان `global` (`UTILITY_TIMER_STARTED_AT` / `UTILITY_TIMER_DURATION_MS` / `VOICE_RATE`). نقلها كان سيقسّم الحالة القابلة للتغيير بين main والوحدة الجديدة ويغيّر السلوك — ممنوع. تُعاد للنظر عند توحيد إدارة الحالة (مرحلة لاحقة).
- `_UnavailableKnowledgeIndex`: نطاق معرفة (من دفعة 3).
- `_build_agent_tools` وجميع `_launch_*`: مرشحة لدفعات لاحقة.

## 3) الملفات المعدلة

| الملف | التغيير |
|---|---|
| `modules/services/__init__.py` | **جديد** — حزمة الخدمات |
| `modules/services/commands.py` | **جديد** (276 سطرًا): 6 دوال + عقد 14 اسمًا |
| `main.py` | حُذفت الكتلة (4288–4496)؛ استيراد الدوال + `bind as _bind_cmd_services`؛ استدعاء الربط قبل `_bind_ui_bridges(` |
| `tests/test_services_extraction.py` | **جديد**: 6 اختبارات عقد (حرفية AST، عقد الربط، الربط المتأخر، مواضع التثبيت، بقاء دوال global في main) |
| `tests/test_command_routing.py` | harness الاستخراج يلحق مصدر commands.py بـ main.py |
| `tests/study_harness.py` | نفس الرقعة |
| `tests/test_veio_background_jobs.py` | `proactive.run_reminder_now(...)` → `commands_src` |
| `tests/test_proactive_engine.py` | ادعاءات التذكيرات المنقولة → `commands_src` (الملف معطوب بيئيًا هنا لكنه يُشغَّل على Windows) |

## 4) أرقام

- `main.py`: 10289 → **10096** (من بداية المرحلة 3: **11737 → 10096** = −1641 سطرًا).
- المجموعة الفرعية (9 ملفات): **93 passed**.
- `ruff check` + `py_compile`: نظيفان.

## 5) القياس الكامل (نفس منهجية دفعة 3)

`QT_QPA_PLATFORM=offscreen pytest tests/ -q --continue-on-collection-errors`

| | أساس `origin/main` @ e89ef91 | بعد الدفعتين 3+4 |
|---|---|---|
| passed | 2750 | **2762** |
| failed | 79 | 79 |
| skipped | 35 | 35 |
| أخطاء جمع بيئية | 13 | 13 |

**قائمة الفشل مطابقة نصيًا سطرًا بسطر (diff = IDENTICAL، 92 سطرًا في الطرفين).** الفرق +12 = 6 اختبارات جسور (دفعة 3) + 6 اختبارات خدمات (دفعة 4). الـ79 failed هي الفشل البيئي المعروف على Linux بلا PySide6/numpy/وسائط.

## 6) تجربة Windows اليدوية المطلوبة (§10.3)

1. أوامر التذكيرات الكاملة: «فكرني … الساعة …»، «مؤقت 5 دقائق»، «اعرض التذكيرات»، وقف/استئناف/إلغاء/تنفيذ الآن بالرقم.
2. أوامر الذاكرة اليومية: «احفظ تفضيل: …»، «تقرير تطور لوكي»، تشغيل/إيقاف الذاكرة المستمرة.
3. «حالة مزودي الذكاء» و«اعرض سجل الأخطاء».
4. «احفظ …» / «امسح …» / «اعرض ذاكرتك».
5. أمر بمزيج أرقام عربية (مثل «اعمل ٣ صور») للتأكد من normalize_arabic_numbers عبر الوحدة الجديدة.
6. تأكيد أن المؤقت (`handle_utility_timer_command` — بقي في main) يعمل كما كان.

## 7) حالة اكتمال الدفعة

- [x] النقل حرفي (حدود AST + تحقق نصي)
- [x] عقد الربط الصارم 14 اسمًا + اختباراته
- [x] رقع harnesses الاستخراجية واختبارات عقد المصدر
- [x] المجموعة الفرعية 93 passed
- [x] القياس الكامل مطابق للأساس (IDENTICAL)
- [x] Ruff + py_compile نظيفان
- [x] تقرير أصلي بالعربية
- [ ] تجربة Windows اليدوية (بقاء على المالك)
