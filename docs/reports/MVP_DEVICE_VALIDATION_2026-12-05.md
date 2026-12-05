# تقرير التحقق الجهازي لعناصر MVP — P4-3

**التاريخ:** 2026-12-05 · **البيئة:** Windows 10 Pro 19045 · Python 3.14.10 · جهاز حقيقي (لا CI فقط)
**نطاق هذه الشريحة:** التحقق التنفيذي للعناصر الـ 36 الموسومة MVP في `docs/plans/PRIORITY_TIERS_PROPOSED_2026-12-05.json` عبر مساراتها الحقيقية.

**قاعدة الأمانة:** لا يُعد أي عنصر `COMPLETED_VERIFIED` بمجرد نجاح اختباره هنا؛ النتيجة أدناه تصف ما أثبته الاختبار فعليًا وما يبقى. عناصر `partial` و`specification_only` تحتاج عملًا هندسيًا (شرائح لاحقة P4-4/P4-5) وليست قابلة للإغلاق بالاختبارات وحدها.

## الأداة والتنفيذ

- ملف الاختبار: `tests/test_mvp_device_validation.py` — مسارات حقيقية (ملفات على القرص، عمليات، psutil، بوابة صلاحيات مركزية حقيقية). الـ Mock الوحيد الموثق: LLM الخارجي في اختبار التخطيط (دالة مُبرمَجة تمر عبر `route()` و`Orchestrator` الحقيقيين).
- أمر التشغيل: `python -m pytest tests/test_mvp_device_validation.py -q`
- النتيجة الفعلية: **14 passed, 1 skipped** (التخطي الموثق أدناه).
- المجموعة الكاملة بعد الإضافة: **1171 passed, 1 skipped** (`python -m pytest -q` — 170 ثانية).
- المصفوفة أُعيد توليدها: `python tools/build_feature_matrix.py` (237 عنصرًا — نفس الإجمالي؛ 18 قدرة CAP أُضيف إليها دليل اختبار حقيقي).

## أ) العناصر الـ 18 الموسومة `implemented_needs_device_test` (أهداف هذه الشريحة)

| # | المعرف | القدرة | النتيجة | الاختبار | ما أثبته فعليًا | المتبقي |
|---|---|---|---|---|---|---|
| 1 | CAP-long_term_memory | الذاكرة طويلة المدى | ✅ PASS | `test_long_term_memory_real_persistence` | إضافة/بحث دلالي + إعادة تحميل من ملف JSONL حقيقي بعد إعادة التشغيل | التكامل مع واجهة المحادثة الفعلية |
| 2 | CAP-short_term_memory | ذاكرة سياق المحادثة | ✅ PASS | `test_short_term_memory_context_shrink_real` | `ContextManager.fit` يخفض السياق للميزانية (حد أدنى موثق 500) ويحفظ آخر رسالة + تقرير صحيح | — |
| 3 | CAP-computer_control | فتح البرامج والمواقع | ✅ PASS | `test_computer_control_real_process_enumeration` | تعداد عمليات Windows حقيقي عبر `WindowsApi` | فتح تطبيق فعلي بمرئيات المستخدم (يحتاج جلسة تفاعلية) |
| 4 | CAP-system_monitor | مراقبة موارد الجهاز | ✅ PASS | `test_system_monitor_real_reads` | قراءات psutil حقيقية (CPU/ذاكرة/قرص) | — |
| 5 | CAP-file_creation | إنشاء وتعديل الملفات | ✅ PASS | `test_file_creation_via_gate_and_real_read_back` | إنشاء ملف بإذن `file_create` + قراءة راجعة مطابقة، ورفض بلا إذن (نص رفض) | — |
| 6 | CAP-file_reading | قراءة المستندات | ✅ PASS | `test_file_creation_via_gate_and_real_read_back` (قراءة راجعة) | قراءة ملف حقيقي كتبه الاختبار | قراءة صيغ ثنائية/PDF خارج الشريحة |
| 7 | CAP-local_file_search | البحث المحلي عن الملفات | ✅ PASS | `test_local_knowledge_base_index_and_search_real` | فهرسة مجلد حقيقي + بحث نصي يعيد النتائج | — |
| 8 | CAP-local_knowledge_base | قاعدة معرفة محلية | ✅ PASS | `test_local_knowledge_base_index_and_search_real` | نفس مسار الفهرسة/البحث الحقيقي | — |
| 9 | CAP-reminders | التذكيرات والتنبيهات | ✅ PASS | `test_reminders_notification_engine_real` | محرك `loky_notify` الحقيقي: ترحيب مرة/يوم + ملخص يومي في ميعاده (21:00) + `render` | جدولة التذكيرات المسماة في وحدة أخرى — فجوة موثقة |
| 10 | CAP-backup_restore | النسخ الاحتياطي | ✅ PASS | `test_backup_restore_real_files` | `daily_backup` ينسخ ملفات حقيقية إلى مجلد نسخ مؤقق | الاستعادة من نسخة قديمة (سيناريو كارثة كامل) |
| 11 | CAP-audit_log | سجل العمليات | ✅ PASS | `test_audit_log_real_structure` | بنية `audit_log.jsonl` الحقيقية (قراءة فقط) + فحص أسرار | — |
| 12 | CAP-permission_gates | صلاحيات منفصلة | ✅ PASS | `test_permission_gate_real_fail_closed` | بوابة مركزية حقيقية (`_configured_gate`): `fs_write` بـ origin غير مصرح ← `PermissionDenied` (فشل مغلق) | — |
| 13 | CAP-task_planning | إدارة المهام | ✅ PASS | `test_task_planning_route_and_orchestrator_real` | `route()` يوجه للمُنفذ الصحيح + `Orchestrator` ينفذ خطة (LLM مُبرمَج — موثق) | تخطيط بنموذج حقيقي (يحتاج مفتاح مزود) |
| 14 | CAP-multi_step_planning | التخطيط متعدد الخطوات | ✅ PASS | `test_task_planning_route_and_orchestrator_real` | تنفيذ خطة متعددة الخطوات عبر `Orchestrator` الحقيقي | نفس ما سبق |
| 15 | CAP-explainable_actions | شرح الإجراءات | ✅ PASS | `test_explainable_actions_grounding_real` | `classify` يعيد تصنيفًا بنوع/تعقيد + `grounding_issues` يكشف ادعاءً بلا مصدر | — |
| 16 | CAP-file_safety_scan | فحص الملفات | ✅ PASS | `test_file_safety_scan_traversal_refused_real` | `create_file` يعقّم `../..` إلى basename داخل `generated/` — صفر كتابة خارج الجذر + رفض أسماء خطرة | TOCTOU على مستوى نظام الملفات (موثق من PR #59) |
| 17 | CAP-usage_analytics | إحصائيات الاستخدام | ⏭️ SKIP | `test_usage_analytics_real_state` | — لا يمكن توليد بيانات استخدام حقيقية ضمن شجرة اختبار معزولة | **يتطلب تشغيل التطبيق الفعلي وتفاعل مستخدم — فجوة تحقق متبقية صريحة** |
| 18 | CAP-model_evaluation_lab | مختبر القياس | ✅ PASS | `test_model_evaluation_lab_offline_checkers_real` | مدققات `_norm`/`_has_number` تعمل بلا نموذج خارجي | قياس بنموذج فعلي |

**خلاصة القسم أ:** 17 PASS + 1 SKIP موثق. لا يوجد أي عنصر من الـ 18 حصل على `COMPLETED_VERIFIED` كامل: CAP-usage_analytics لم يُتحقق منه إطلاقًا، وعناصر PASS الأخرى تبقى موسومة `implemented_needs_device_test` في المصفوفة إلى أن يقرر المالك ترقيتها بعد مراجعة هذا التقرير — الأثر الحقيقي لهذه الشريحة هو استبدال "يحتاج اختبارًا" بـ"اختبار حقيقي مُنفذ بنجاح على الجهاز" لـ 17 عنصرًا.

## ب) العناصر الـ 9 الموسومة `partial` — خارج نطاق الاختبار (عمل هندسي مطلوب)

| المعرف | القدرة | الحالة | المسار |
|---|---|---|---|
| LOKY-001 | مدير الموديلات والمزودين | partial | مُحسّن في P4-2 (توجيه Gemini أساسي + بدائل) — الباقي: مزامنة مواصفات كاملة |
| LOKY-002 | تنفيذ المهام المركبة | partial | تنفيذ جزئي — يغطيه جزئيًا اختبار Orchestrator أعلاه |
| LOKY-005 | التراجع واستعادة الملفات | partial | عمل هندسي متبقٍ |
| LOKY-007 | خريطة المعرفة المترابطة | partial | عمل هندسي متبقٍ |
| LOKY-016 | الحارس الأمني | partial | مرتبط ببوابة K-001 (P4-5) |
| LOKY-021 | ذاكرة الأحداث الزمنية | partial | عمل هندسي متبقٍ |
| LOKY-041 | طبقة تحكم موحدة بالتطبيقات | partial | مرتبط بـ P4-5 (Windows MCP خلف البوابة) |
| CAP-answer_quality_lab | مدقق جودة الإجابات | partial | عمل هندسي متبقٍ |
| CAP-hybrid_runtime | توزيع محلي/سحابي | partial | عمل هندسي متبقٍ |

## ج) العناصر الـ 9 الموسومة `specification_only` — لا يوجد تنفيذ (لا يجوز اختبارها)

LOKY-050 (البحث الطبيعي عن الملفات) · LOKY-059 (الحماية الحرارية) · LOKY-060 (مدير استهلاك الموارد) · LOKY-063 (مركز الإشعارات الذكي) · LOKY-068 (تسجيل جلسات التحكم وإعادتها) · LOKY-115 (كاشف الفجوات المعرفية) · LOKY-117 (استخراج المعرفة) · LOKY-135 (سجل القرارات الشخصية) · LOKY-138 (مختبر قياس الذكاء).

هذه لا يمكن "إغلاقها" في شريحة تحقق — تحتاج تنفيذًا في شرائح لاحقة وفق أولويات المالك.

## الحكم

- نتيجة الشريحة: **P4-3 منفذة بصدق** — 17/18 هدفًا مثبتة باختبار حقيقي ناجح على جهاز Windows، و1 SKIP بسبب بيئي موثق لا يمكن محاؤه إلا بتشغيل التطبيق الفعلي.
- لا يرفع هذا التقرير حالة أي قدرة في المصفوفة تلقائيًا — ترقية الحالات قرار مالك بعد مراجعته.
- المجموعة الكاملة: 1171 passed, 1 skipped — لا انحدارات.
