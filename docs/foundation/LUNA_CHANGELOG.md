# LUNA CHANGELOG — سجل تغييرات مهمة إعداد الأساس

> التاريخ: 2026-12-04 · الفرع: `vibe/foundation-1edab4` من `main` (`509eb41`).

## [غير مُصدَّر] — Foundation Preparation

### مضاف

- **حزمة `modules/foundation/`** (10 وحدات، stdlib فقط، بلا Qt):
  - `contracts.py` — ModuleManifest + حالات التنفيذ (IMPLEMENTED/SAMPLE/CONTRACT_ONLY/NOT_IMPLEMENTED) + 10 أدوار + 8 مستويات صلاحيات + تحقق صارم.
  - `registry.py` — ServiceRegistry (تسجيل/اكتشاف بالدور/تهيئة كسولية/حل طوبولوجي/عزل فشل/إيقاف عكسي).
  - `events.py` — EventBus + 18 مخطط حدث إلزاميًا (رفض الأسماء غير المعروفة والحقول الناقصة، عزل مشتركين، thread-safe).
  - `tasks.py` — دورة حياة مهمة موحدة (9 حالات، انتقالات قانونية مفروضة، موافقات، تقدّم، إلغاء).
  - `permissions.py` — PermissionManager + ApprovalManager (موافقات session/once بTTL وإبطال وسجل تدقيق وإيقاف طوارئ).
  - `logging_setup.py` — سجلات JSONL منظمة + `redact()` لأسرار + أكواد أخطاء متحقق منها.
  - `config.py` — تحقق تكوين بالمخطط (types/required/defaults/choices/min/max).
  - `db_migrations.py` — أساس ترحيلات SQLite (ترتيب إلزامي، آمن لإعادة التطبيق، rollback كامل).
  - `examples.py` — 3 أمثلة مرجعية مميزة الحالة: EchoProvider (SAMPLE)، ShortTermMemory (SAMPLE)، BrowserAutomationContract (CONTRACT_ONLY).
- **64 اختبارًا جديدًا**: `test_foundation_contracts.py` (20)، `test_foundation_events_tasks.py` (24)، `test_foundation_security_infra.py` (20).
- **11 وثيقة أساس** في `docs/foundation/` (هذه الحزمة).

### مُعدَّل

- لا شيء — **main.py والتطبيق القائم لم يُلمَسا إطلاقًا** في هذه المهمة (عن قصد: ربط الأساس مرحلة قادمة).

### نتائج مقاسة

- قبل: 896 ناجحًا (main + PR #47 غير مدمج حينها: 879 على main الصافية).
- بعد: **943 ناجحًا / 0 فاشل** (879 + 64) — `943 passed in 43.53s`.
- `py_compile` سليم لكل وحدات foundation.
