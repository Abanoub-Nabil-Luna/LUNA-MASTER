# تقرير تنفيذ المستوى A الخفيف — LOKY-052/116 + LOKY-134 + LOKY-158 (10 ديسمبر 2026)

البنقود الثلاثة الأخفاء من [سجل اعتماد المصادر المفتوحة](../research/TIER_A_OPEN_SOURCE_ADOPTION_2026-12-10_AR.md) (PR #133)، بعد إنجاز الأصعب في PR #135 و #136 و #137.

## 1) LOKY-052 + LOKY-116 — الترجمة offline متعددة اللغات (Argos Translate — MIT)

- الوحدة: `modules/integration/loky_translation.py` — تحليل اتجاهات، تطبيع رموز اللغات، مسرد حتمي لثبات المصطلحات، وترجمة أسطر تحافظ على البنية.
- بلا حزمة اللغة = `unavailable_needs_setup` مع أمر التنزيل اليدوي؛ بعد التنزيل يعمل offline تمامًا.
- الاختبارات: `tests/test_loky_translation.py` (10) بمترجم محقون.

## 2) LOKY-134 — الجدولة التكيفية للمذاكرة (fsrs — MIT، خوارزمية Anki)

- الوحدة: `modules/study/loky_adaptive_scheduler.py` — تحويل الإجابات إلى تقييمات FSRS، حالات الاستحقاق (متأخرة/قريبًا/مجدولة)، ترتيب الطابور، وغلاف رقيق للمراجعة ببطاقات قواميس قابلة للتخزين في SQLite.
- الاختبارات: `tests/test_loky_adaptive_scheduler.py` (7) بحزمة fsrs محقونة.

## 3) LOKY-158 — جسر MCP الموحد (MCP Python SDK الرسمي — MIT)

- الوحدة: `modules/integration/loky_mcp_client.py` — تحقق أمني قبل أي اتصال: قائمة تنفيذية مسموحة للـ stdio، وHTTP على loopback فقط، ورفض أنماط الأسرار — لا اتصال بغير ذلك.
- الجسر رقيق فوق جلسة محقونة؛ بلا SDK = حالة صادقة.
- الاختبارات: `tests/test_loky_mcp_client.py` (10) بلا اتصال حقيقي.

## الصدق

- **الاختبارات لم تُشغَّل بعد**: `python -m pytest tests/test_loky_translation.py tests/test_loky_adaptive_scheduler.py tests/test_loky_mcp_client.py -v`
- لا ربط بعد بمجرى `main.py` (ترجمة الوكيل، مركز الدراسة، مركز الإضافات) — كل ربط قرار مالك.
- بعد الدمج: السجلات الأربعة ترتقي إلى `partial`؛ الأعلى بعد تشغيل حقيقي.
- تعارض محتمل على `requirements-optional.txt` مع PR #135/#136/#137 — الحل: الإبقاء على كل الأقسام بالترتيب.