# تقرير المرحلة 3 — الدفعة 3: استخراج جسور الواجهة (UI Bridges)

**الفرع:** `vibe/phase3-bridges-2c756d` (من `origin/main` @ `e89ef91`)
**ملاحظة توثيقية:** كان العمل مبدئيًا على `vibe/phase3-ui-extraction` (PR #154) لكن PR #154 **تم دمجه في main** قبل تسجيل الدفعة 3، ولذلك نُقلت التغييرات إلى فرع و PR جديدين من رأس main الحالي (الذي يتضمن أيضًا دمج إعادة بناء تحكم الإيماءات #136).

## النطاق

نقل **4 جسور واجهة** و **حزمة `_WorkspaceParts`** من `main.py` إلى `modules/ui/bridges.py` و `modules/ui/widgets.py`، مع عقد ربط صارم واختبارات عقد، دون أي تغيير سلوكي.

## 1) الملفات المنقولة/المعدلة

| الملف | نوع التغيير |
|---|---|
| `modules/ui/bridges.py` | **جديد** (136 سطرًا): 4 جسور + عقد `REQUIRED` + `bind()` + `bound()` |
| `modules/ui/widgets.py` | أُلحقت `_WorkspaceParts` منقولة حرفيًا |
| `modules/ui/__init__.py` | يصدّر عناصر widgets + الجسور + `bind_bridges` |
| `main.py` | حُذفت الكتل المنقولة؛ أُضيف الاستيراد واستدعاء `_bind_ui_bridges(...)` بالـ12 اسمًا قبل `_bind_ui_services(` |
| `tests/test_ui_extraction.py` | 7 اختبارات جسور جديدة + تقوية ستاب `_ensure_minimal_qt` |
| `tests/test_workers_extraction.py` | ستاب `_ensure_complete_qt` يستكمل الوحدة الموجودة بدل استبدالها (كان يقضي على أسماء Qt ويكسر استيراد الجسور وقت الجمع) |
| `tests/test_veio_background_jobs.py` | رقع عقد المصدر: مرجع الجسر → `bridges_src` |
| `tests/test_proactive_engine.py` | رقع عقد المصدر: تعريف `bridges_src` داخل الدالتين المعنيتين (كان معرّفًا في دالة مجاورة فقط — خطأ F821 رصده Ruff) |

## 2) الجسور المنقولة — تحقق حرفي

| الجسر | المسؤولية | التحقق |
|---|---|---|
| `_SourcesVisibilityFilter` | فلتر رؤية مصادر عند أحداث النافذة | نصي ✓ 100% |
| `_IntegrationTestBridge` | جسر اختبار الاتصال | نصي ✓ 100% |
| `_ReminderDeliveryBridge` | تسليم التذكيرات لجلسة المحادثة | نصي ✓ 100% |
| `_AgentJobCompletionBridge` | إشعارات اكتمال مهام الخلفية على خيط GUI | نصي ✓ 100% |
| `_WorkspaceParts` | NamedTuple لأجزاء مساحة العمل | نصي ✓ 100% |

**عقد الربط:** `bind(**services)` يقبل بالضبط الأسماء الـ12: `CHAT_DATA, LOK, chat, proactive, window, persist_chats, render_message_html, scroll_chat_to_end, refresh_chat_list, refresh_sources_panel, _deliver_reminder_to_session, add_chat_message` — يرفض الناقص والزائد (نمط `modules/workers/background.py`). النمط الأصلي في main كان إسنادات `globals()` ساكنة؛ التكييف المعلن الوحيد هو تغليفها بعقد صريح — سلوك التشغيل مطابق.

## 3) أرقام

- `main.py`: 10350 → **10289** على هذا الفرع (الأساس تحرك مع دمج #136؛ ومن بداية المرحلة 3: **11737 → 10289** = −1448 سطرًا).
- اختبارات الجسور الجديدة: 7 (عقد المصدر، عقد الربط الصارم، حارس «لا إعادة إسناد بعد الربط»، بقاء مواضع التثبيت في main).
- المجموعة الفرعية (7 ملفات): **86 passed**.
- `ruff check` على كل المعدل + `main.py`: **نظيف**.
- `py_compile`: ناجح لكل المعدل.

## 4) القياس الكامل (المنهجية المعتمدة)

`QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q -p no:cacheprovider --continue-on-collection-errors`

| | أساس `origin/main` @ e89ef91 | هذا الفرع |
|---|---|---|
| passed | 2750 | **2756** |
| failed | 79 | 79 |
| skipped | 35 | 35 |
| أخطاء جمع (بيئية: PIL/numpy/libglib) | 13 | 13 |

**قائمة الفشل مطابقة نصيًا سطرًا بسطر (diff = IDENTICAL، 92 سطرًا FAILED/ERROR في الطرفين).** الفرق الإيجابي +6 = اختبارات الجسور الجديدة (السابع يُحسب ضمن ملف موجود بالأساس). الـ79 failed هي نفسها الفشل البيئي المعروف على Linux بلا PySide6/numpy/مكتبات وسائط.

**تنبيه منهجي موثق:** القياسات السابقة في الدفعتين 1–2 كانت تقارن ملفات الفشل بدون `--continue-on-collection-errors`، ما يعني أن pytest كان يتوقف قبل تشغيل أي اختبار والمقارنة فارغة عمليًا. هذا التقرير يصحح المنهجية للدفعة 3 وما بعدها؛ يُوصى بإعادة قياس الدفعتين السابقتين بنفس الطريقة قبل إعلان اكتمال المرحلة 3.

## 5) ما بقي في main عمدًا

- `_UnavailableKnowledgeIndex`: نطاق معرفة وليس واجهة — يُعالج في دفعة خدمات لاحقة.

## 6) تجربة Windows اليدوية المطلوبة (§10.3)

1. تسليم التذكيرات إلى جلسة محادثة نشطة (`_ReminderDeliveryBridge`) — توقيت الخيط GUI.
2. إشعارات اكتمال مهام الخلفية (`_AgentJobCompletionBridge`) — `settled` عبر `Signal/Slot` حقيقية.
3. فلتر المصادر عند resize/تغير حالة النافذة (`_SourcesVisibilityFilter`).
4. زر اختبار الاتصال (`_IntegrationTestBridge`).
5. فتح النافذة الرئيسية والتأكد من تجميع مساحة العمل (`_WorkspaceParts`).

## 7) حالة اكتمال الدفعة

- [x] النقل حرفي مع تحقق نصي موثق
- [x] عقد الربط الصارم + اختباراته
- [x] رقع اختبارات عقد المصدر الثلاثة
- [x] المجموعة الفرعية 86 passed
- [x] القياس الكامل مطابق للأساس (قائمة فشل IDENTICAL)
- [x] Ruff نظيف + py_compile ناجح
- [x] تقرير أصلي بالعربية
- [ ] تجربة Windows اليدوية (بقاء على المالك)
