# FOUNDATION_HARDENING_REPORT — تقرير تحصين وحدات الأساس

> الحالة: IMPLEMENTED / UNIT TESTED / INTEGRATION TESTED
> التثبيتات: `0d1c013` (تحصين) + `b39d10b` (إصلاح اختبار) + `66b1be1` (تكامل)

## ملخص العيوب المُصلحة (بالمصدر والأدلة)

| الوحدة | العيب قبل | الإصلاح | الدليل (اختبار) |
|---|---|---|---|
| `contracts.py` | إصدار = نص غير فارغ فقط؛ أحداث manifests بلا فحص مقابل `EVENT_SCHEMAS` | semver صارم `X.Y.Z` (`_SEMVER_RE`) + رفض أحداث خارج المخططات + اعتماديات صالحة/غير ذاتية | `test_semver_*`, `test_manifest_events_*` (30 اختبارًا في `test_foundation_hardening.py`) |
| `events.py` | لا فحص أنواع/حقول؛ فشل المشتركين صامت؛ التاريخ يتأثر بتعديل الحمولة | أنواع حقول (`_FIELD_TYPE_RULES`)، رفض حقول غير معروفة، `on_subscriber_error` + `subscriber_errors` مراقَبة، `deepcopy` للحمولة في التاريخ، `message.failed` | `test_unknown_field_rejected`, `test_subscriber_failure_isolated_and_observable`, `test_history_isolated_from_mutation`, `test_message_failed_schema` |
| `permissions.py` | `revoke_session` يرجع True دائمًا؛ `_session_allowed` حالة موازية ميتة؛ TTL سالب مقبول | إرجاع `count > 0`، حذف الحالة الميتة (المصدر = سجل الموافقات)، رفض `ttl_minutes <= 0`، `active_session_permissions()` مشتقة | `test_revoke_session_returns_true_only_if_revoked`, `test_invalid_ttl_rejected`, `test_session_permissions_derived` |
| `tasks.py` | `resolve_approval` يعدّل الميتاداتا قبل فحص الانتقال؛ `verify` يكمل بأي قيمة truthy | الانتقال أولًا ثم الميتاداتا؛ `verify` يتطلب dict؛ `passed is True` فقط → COMPLETED؛ `False`/أي قيمة أخرى → FAILED مع سبب | `test_verify_truthy_string_does_not_complete`, `test_verify_false_records_error`, `test_denied_metadata_not_left_behind` |
| `registry.py` | المصانع تنفّذ تحت القفل العام (خطر deadlock/إعادة تهيئة)؛ أخطاء الإيقاف صامتة | قفل لكل وحدة + فحص مزدوج + **المصنع خارج القفل العام** + إعادة تحقق بعد المصنع؛ `on_stop_error` + `last_stop_errors` | `test_concurrent_init_once`, `test_factory_calls_registry`, `test_stop_errors_observable`, `test_stop_error_hook` |
| `logging_setup.py` | لا نمط Bearer؛ فشل الكتابة يبدو نجاحًا | نمط `Bearer\s+[A-Za-z0-9._\-]{8,}`؛ عدّاد `write_failures` + `_warn_once` على stderr "audit records are NOT persisted" | `test_bearer_redacted`, `test_write_failure_counted` |

## ما لم يُغيَّر عمدًا

- `config.py` و`db_migrations.py`: مراجعة + اختباراتها القائمة سليمة؛ **لا دمج SQLite كتخزين تشغيلي** — أساس ترحيل مستقبلي فقط (موثق في `LUNA_FOUNDATION_STATUS.md`).
- لا صيغ JSON للذاكرة/المحادثات لم تُلمس.

## الأدلة العددية

- قبل التحصين: خط الأساس 943 → بعد إضافة 30 اختبار تحصين: 973 → بعد إصلاح اختبار TTL: **997 ناجح / 0 فاشل**.
- بعد التكامل والأمن (+40): **1037 ناجح / 0 فاشل** — لا اختبار قديم أُضعف ليمرّ؛ اختبار TTL القديم وحده أُعيد كتابته لأنه كان يعتمد على حيلة `ttl_minutes=-1` أصبحت مرفوضة عمدًا (الرفض هو السلوك المطلوب).
