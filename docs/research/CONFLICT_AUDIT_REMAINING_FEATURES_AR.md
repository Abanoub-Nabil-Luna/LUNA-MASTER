# حصر تعارض الميزات المتبقية مع قدرات لونا الحالية

بناءً على تعليماتك: «احذف منهم كل الي هيتعارض مع لونا الحالية وقدراتها» — هذا
الحصر الكامل لكل الميزات الجزئية المتبقية (160 بند LOKY + 29 وحدة يتيمة في
`modules/core`) مقابل القدرات الموصولة فعلًا في `main.py` ومراكز المجموعات.

## أ) ما حُذف من المجموعة 12 نفسها (تعارض مباشر)

| الميزة | القدرة الموجودة في لونا | القرار |
| --- | --- | --- |
| LOKY-025 تنظيم الملفات التلقائي | `GROUP_THREE.organize_files` (معاينة + تأكيد، main.py:4993) | حُذفت من المجموعة 12 — لا تكرار |
| LOKY-050 البحث الطبيعي عن الملفات | أداة `search_user_files` (بحث أسماء ومحتوى بصلاحية privacy_read) + `search_files` لمصادر المذاكرة | حُذفت من المجموعة 12 — لا تكرار |

## ب) الوحدات اليتيمة المكررة (تطبيق ثانٍ لقدرة موصولة بالفعل — مُستبعدة من الدفعة)

هذه وحدات موجودة في `modules/core` لكن غير مستوردة، وميزتها مُنفّذة فعلًا في مراكز المجموعات بوحدات أخرى موصولة:

| الوحدة اليتيمة | الميزة | القدرة الموصولة المكافئة |
| --- | --- | --- |
| `loky_compound_commands` | 082 الأوامر المركبة | `GROUP_ONE.create_compound_task` (صفحة 2) |
| `loky_thermal_guard` | 059 الحماية الحرارية | `GROUP_SIX.evaluate_thermal` (صفحة 59) |
| `loky_work_sessions` | 084 مدير جلسات العمل | `GROUP_SIX.list_sessions` (صفحة 84) |
| `loky_auto_documentation` | 089 التوثيق التلقائي | `GROUP_SIX.generate_docs` (صفحة 89) |
| `loky_regression_detector` | 145 كاشف التراجع | `GROUP_SIX.list_baselines` (صفحة 145) |
| `loky_user_experiment_log` | 079 سجل تجارب المستخدم | `GROUP_SEVEN.log_event` (صفحة 79) |
| `loky_evolution_map` | 058 خريطة التطور | `GROUP_EIGHT.evolution_map` (صفحة 58) |
| `loky_hypothesis_lab` | 111 مولّد الفرضيات | `GROUP_NINE.generate_hypotheses` (صفحة 111) |
| `loky_knowledge_gap_detector` | 115 كاشف الفجوات | `GROUP_NINE.gap_report` (صفحة 115) |
| `loky_project_portfolio` | 136 محفظة المشاريع | `GROUP_TEN.create_project` (صفحة 136) |
| `loky_resource_budgets` | 060 مدير استهلاك الموارد | `GROUP_EIGHT` + `ProcessMonitor` في `lok_capabilities` |
| `luna_avatar_identity` | هوية الشخصية | نظام الأفاتار الموصول (`luna_avatar_companion/display/host`) |

## ج) خارج الميزانية (تحتاج مفتاح LLM أو تثبيتًا ثقيلًا — مستبعدة بهدوء)

| الوحدة/الميزة | السبب |
| --- | --- |
| `loky_providers`، `loky_litellm_backend`، `loky_hybrid_runtime` | مزوّدات LLM ومفاتيح مدفوعة |
| `loky_finetuning` | LoRA/QLoRA — تثبيت ثقيل جدًا لجهاز المستخدم |
| `loky_vector_memory` | فهرسة دلالية تحتاج نماذج تضمين ثقيلة |
| `loky_plugin_signatures` | تحقق Sigstore — تثبيت اختياري ثقيل |
| `loky_memory_graphiti`، `loky_memory_mem0`، `loky_memory_plus` | طبقات ذاكرة خارجية اختيارية |

## د) مرشّحة للربط في الدفعة القادمة (وحدة جاهزة + بلا قدرة مكافئة موصولة) — ✅ تم الربط كاملًا

تم ربط الوحدات الست كلها في **المجموعة الثالثة عشرة** (`modules/core/loky_group13.py`)
مع مركز مدمج في `main.py` (تبويب 14) واختبارات `tests/test_group_thirteen.py`:

1. `loky_archive_index` — 047 الأرشيف الذكي (فهرسة SHA-256 + بحث بالوسوم) ✅
2. `loky_task_evidence` — 076 إثبات إنجاز المهام بالأدلة ✅
3. `loky_source_rights` — 057 حقوق المصادر ✅
4. `loky_gradual_autonomy` — 092 الاستقلالية التدريجية ✅
5. `loky_experience_reasoning` — 097 التعلّم من الخبرة ✅
6. `loky_capability_benchmark` — 138 قياس قدرات النموذج ✅

## هـ) بنية تحتية للقراءة فقط (ربط اختياري منخفض الأولوية)

- `lok_feature_catalog`، `loky_unified_architecture` — فهارس كتالوج للقراءة.
- `loky_context`، `loky_error_log`، `loky_document_tools` — أدوات داخلية صغيرة تُستهلك وقت الحاجة.
