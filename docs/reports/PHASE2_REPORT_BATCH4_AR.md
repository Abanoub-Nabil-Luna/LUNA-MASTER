# المرحلة الثانية — الدفعة 4 (الختامية): إكمال بنود التوحيد الأربعة

**الفرع:** `vibe/phase2-secrets-unification` · **PR:** #150 · **التحقق:** Linux محلي (CI معطل بالفوترة — قرار المالك «اشتغل عادي»)

## أ) هجرة أنماط الأسرار — قائمة الاستثناء انخفضت من 8 إلى 1

سبع وحدات هُجرت إلى `foundation/secrets.py` وحُذفت من `SECRET_PATTERN_EXEMPT_MODULES`:

| الوحدة | طبيعة الاستخدام قبل | بعد الهجرة |
|---|---|---|
| `core/lok_web.py` | `_SENSITIVE` (كشف حساسية نتائج ويب) | `looks_like_secret()` + نمط محلي للأرقام/الإيميل فقط (لا توكينات) |
| `core/loky_error_log.py` | 3 `re.sub` بعلامات محلية | `SECRET_ASSIGNMENT_PATTERN` + خريطة علامات محلية للتوافق + `scrub_text` كخط خلفي أوسع |
| `core/loky_finetuning.py` | قائمة نمطين | `TOKEN_PATTERNS` + `SECRET_ASSIGNMENT_PATTERN` |
| `core/loky_group6.py` | `secret_key` و`_SECRET_ECHO` | `ANY_TOKEN_PATTERN` (مُصدَّر جديد من المركز) |
| `core/loky_windows_native.py` | نمطا كشف UI | `SECRET_ASSIGNMENT_PATTERN` + `ANY_TOKEN_PATTERN` |
| `foundation/logging_setup.py` | 5 أنماط `redact()` | `scrub_text(replacement='[REDACTED]')` |
| `integration/loky_mcp_client.py` | `SECRET_PATTERNS` للرفض | `looks_like_secret()` (أوسع: رفض بالذكر) |

`main.py` يبقى مثبتًا (fallback دفاعي موثق لمعالج الانهيار المبكر).

**توسعات المصدر المركزي (دمج الأفضل، لا نقل كما هو):**
- عتبات موحدة على **الأوسع** بين الأنظمة السابقة: `sk-`/`gsk_` ≥8 (كانت 16 في المركز و8 في logging_setup)، `AKIA` ≥12 (كانت 16)، `AIza` ≥20 (كانت 30 — مثبتة باختبار error_log)، `gh[pousr]_` ≥8.
- `github_pat_` أُضيف لنمط `github_token` (كانت تغطيه windows_native فقط) — الأسماء المتعاقد عليها لم تتغير (`test_token_patterns_names_are_stable_contract` يمر).
- `bearer` أُضيف لمفاتيح التخصيص المركزية.
- مُصدَّر جديد: `ANY_TOKEN_PATTERN` — يُبنى من `TOKEN_PATTERNS` وحدها فأي توسعة مستقبلية تنتقل تلقائيًا.

## ب) توحيد شكل `add` في الذاكرة

- **الآن كلا الطرفين — وفي كل المسارات الأربعة — يقبل `str` أو `list`:**
  - `SemanticMemory.add`: `str` → dict كما كان؛ `list` → `{'action', 'count', 'added', 'items'}` (شكل جديد بلا مستدعين سابقين).
  - `SemanticAdapter.add`، محركا `mem0`/`graphiti`: تطبيع `str` → `[str]` قبل المعالجة.
- **اكتُشف أثناء التنفيذ:** تمرير `str` لمحرك كامل العقد كان يخزّنه **حرفًا حرفًا** (23 صفًا لنص واحد) — سلوك خاطئ صُحح وأُثبت باختبار حزمة التوافق على كل مسارات البناء.
- شكل الإرجاع (dict مقابل int) والفلترة (kind/project مقابل metas) يظلان تضاربين **مثبتين** في `test_known_contract_divergences_are_pinned` — توحيدهما عمل متعمد لدفعة قادمة.

## ج) دمج راوتر النقل في الموجّه الموحد

- **فحص فعلي أولاً:** `loky_providers.ProviderRouter` **لا يستورده أي كود تشغيل** — الإنتاج يمر كله عبر `ModelRouter`. النظامان يتشاركان المفاتيح (`KEY_ENVS`) ونقاط النهاية، و`ModelRouter` يغطي: fallback مُصرَّح، توجيه مهام (`LOKY_TASK_PROVIDER_MAP`)، وضع خصوصية صارم، سباق تحوّط، توقيتات.
- **الفجوة الوحيدة الحقيقية:** قاطع الدائرة العابر للنداءات (نقطة قوة ProviderRouter الفريدة) — **دُمج في `ModelRouter`**:
  - `_trip_breakers`: فشل كامل مؤقت (زحمة/بطء/انقطاع) → راحة 60ث (`LOKY_PROVIDER_COOLDOWN_S`) قبل أي نداء جديد؛ أخطاء المصادقة/المفاتيح لا تفتح راحة (تُصلَح بالإعداد وتُكتشف فورًا).
  - عند هبوط كل المسارات: يُجرَّب الجميع بدل الفشل الفوري (نفس دلالة ProviderRouter).
  - `breaker_status()` + حقل `cooldowns` في `status()` — تشخيص بلا أسرار.
  - 3 اختبارات جديدة (فتح/تخطي الهابط/لا فتح على auth/انتهاء مدة الراحة).
- `loky_providers.py` بقي مكون نقل مرجعيًا قابلًا للحقن (تختبئ به اختبارات التوجيه البديلة) — الحارس يثبت أن كود التشغيل لا يستورده، والتوثيق محدّث. حذفه أو إعادة بناء الإنتاج فوقه قرارة أكبر من نطاق دفعة توحيد ويحتاج تجربة Windows.

## د) مراجعة قواعد التخزين والاحتفاظ

- تقرير تدقيق كامل: `docs/reports/PHASE2_STORAGE_RETENTION_AUDIT_AR.md` — مصدر حقيقة واحد لكل نوع بيانات، جدول مصادر/قواعد/من يفرض، منع الكتابة المزدوجة، الخصوصية.
- **إصلاح فجوة حقيقية:** حد 45 يومًا في `DailyAdaptiveMemory` كان **معلنًا بلا تنفيذ** (لا قص للأيام القديمة إطلاقًا) — فُرض الآن `_prune_old_days` عند كل كتابة (فشل-محافظ) مع اختبار مثبت.
- `luna_retention` (7 أيام سجلات + محو تسجيلات الجلسات المغلقة + عزل ذاكرة المستخدم) مراجَع ويغطيه `test_luna_retention.py` (10 اختبارات) — بلا تغييرات.

## التحقق المنفذ

```
pytest (24 ملفًا حزمًا): 266 passed / 0 failed
ruff check .: All checks passed
py_compile لكل الملفات المعدلة: OK
```

المعارف البيئية المثبتة على main النظيف (لا تصلح هنا ولا تُنسب لهذه الدفعة):
`test_safety_and_pdf_layout.py` (4 — reportlab)، `test_mvp_device_validation.py::test_computer_control_real_process_enumeration`، `test_asr_provider_flip.py` (2)، `test_windows_native.py` (19 — تحتاج Windows حقيقي).

## المتبقي (بصراحة)

1. توحيد شكل إرجاع `add` (dict مقابل int) — مثبت، يحتاج قرارًا بالهجرة.
2. فلترة الذاكرة (kind/project مقابل metas) — مثبتة.
3. حذف `loky_providers.py` أو إعادة بناء الإنتاج فوق نقل واحد — قرار معماري كبير يحتاج تجربة Windows (اختباراته الثلاثة تظل تعمل).
4. الحارس المعماري لقاعدة «لا تنظيف أسرار مكرر» بات أشد (قائمة استثناء بند واحد) — توسعات مستقبلية للأنماط تتم في المركز فقط.
