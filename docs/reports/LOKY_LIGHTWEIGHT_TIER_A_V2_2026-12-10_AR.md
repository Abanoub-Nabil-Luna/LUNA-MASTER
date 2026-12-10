# تقرير تنفيذ المستوى A الخفيف — LOKY-052/116 + LOKY-134 (10 ديسمبر 2026)

بديل PR #138 المُغلق بعد مراجعة المالك: **أُسقط جزء MCP (LOKY-158)** لأنه يكرر معمارية عميل MCP القائمة (مركز الإضافات + `docs/foundation/MCP_CLIENT_ARCHITECTURE_AR.md`) — التفاصيل في [مراجعة التنفيذ](../research/TIER_A_IMPLEMENTATION_REVIEW_2026-12-10_AR.md).

## 1) LOKY-052 + LOKY-116 — الترجمة offline متعددة اللغات (Argos Translate — MIT)

- الوحدة: `modules/integration/loky_translation.py` — تحليل اتجاهات، تطبيع رموز اللغات، مسرد حتمي لثبات المصطلحات، وترجمة أسطر تحافظ على البنية.
- بلا حزمة اللغة = `unavailable_needs_setup` مع أمر التنزيل اليدوي؛ بعد التنزيل يعمل offline تمامًا.
- الاختبارات: `tests/test_loky_translation.py` (10) بمترجم محقون.

## 2) LOKY-134 — الجدولة التكيفية للمذاكرة (fsrs — MIT، خوارزمية Anki)

- الوحدة: `modules/study/loky_adaptive_scheduler.py` — تحويل الإجابات إلى تقييمات FSRS، حالات الاستحقاق، ترتيب الطابور، وغلاف رقيق للمراجعة ببطاقات قواميس قابلة للتخزين في SQLite.
- الاختبارات: `tests/test_loky_adaptive_scheduler.py` (6) بحزمة fsrs محقونة.

## الصدق

- **الاختبارات لم تُشغَّل بعد**: `python -m pytest tests/test_loky_translation.py tests/test_loky_adaptive_scheduler.py -v`
- لا ربط بعد بمجرى `main.py` (ترجمة الوكيل، مركز الدراسة) — كل ربط قرار مالك.
- بعد الدمج: السجلات الثلاثة ترتقي إلى `partial`؛ الأعلى بعد تشغيل حقيقي.
- تعارض محتمل على `requirements-optional.txt` مع PR #135/#136 — الحل: الإبقاء على كل الأقسام.