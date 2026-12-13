# تقرير التنفيذ — دفعة سلامة `main` وسلامة السجلات (2026-12-13)

## نطاق هذه الدفعة (بصدق)

هذه الدفعة **ليست** دفعة قدرات جديدة. القياس الفعلي لخط الأساس على `main`
(`6f6415f`) كشف **16 اختبارًا فاشلًا فعلًا** رغم أن تقارير سابقة ادّعت «صفر
إخفاقات حقيقية». قاعدة المشروع: لا يُبنى فوق أساس أحمر. فكانت هذه الدفعة
إصلاحًا كاملًا للأساس قبل أي قدرة جديدة، مع إعادة توليد كل السجلات المشتقة.

## سبب الفشل الجذري (مُثبت بالفحص لا بالافتراض)

1. **إضافة LOKY-161 (المعلّم الذكي) دون مزامنة السجلات المشتقة:** الكتالوج صار
   161 ميزة، لكن `LOKY_UNIFIED_226_MAP_AR.json` بقي 237 عنصرًا، ومصفوفة التتبع
   بقي 238/234، و`loky_foundation.py` كان يتحقق من 160 بشكل مُثبَّت، واختبارات
   `test_unified_architecture.py` كانت تتوقع 237/160.
2. **تجاوز سياسة صدق السجل:** دمج سابق ضبط `study_center.runtime_connected=True`
   في السجل والتدقيق بينما `verified=False` وسياسة المشروع (موثقة في docstring
   السجل نفسه واختباراته) تُثبّت «لا وصل تشغيليّ معلن دون تحقق». عاد إلى `False`.
3. **اختبارات تقرأ ملفات shims مسطّحة:** 6 اختبارات مصدر كانت تقرأ
   `modules/core/lok_capabilities.py` و`loky_computer_agent.py` و
   `loky_agent_loop.py` المسطّحة التي تحولت إلى طبقات توجيه — حُوِّلت لتقرأ
   ملفات التنفيذ الحقيقية في `core_foundation/` و`agents/`.
4. **بوابة Ruff حمراء على `main` نظيف:** 330 إشارة F821 في
   `voice_runtime.py` (151) و`chat_runtime.py` (12) و`feature_centers.py` (2) —
   كلها أسماء تُربط متأخرًا بعقد `bind()/REQUIRED` من `main.py` (نفس النمط
   الموثق سابقًا لـ`background.py`). أُضيفت للإعداد بنفس التبرير.

## جدول الاستبدال/التحديث

| الملف | القرار | السبب | التعديل |
|---|---|---|---|
| `data/catalogs/LOKY_UNIFIED_226_MAP_AR.json` | إعادة توليد | إضافة LOKY-161 ومزامنة counts (238/161) | توليد من `UnifiedArchitecture.export()` — لا تعديل يدوي |
| `docs/reports/FEATURE_TRACEABILITY_MATRIX_AR.json` + SUMMARY | إعادة توليد | اشتقاق صحيح بعد الخريطة الجديدة | `tools/build_feature_matrix.py` (238 عنصرًا) |
| `data/catalogs/LOKY_SYSTEMS_60_AUDIT_AR.json` + CATALOG | تحديث حالة | `runtime_connected` للدراسة `True→False` (سياسة الصدق) | القيمة الوحيدة المتغيرة؛ `implementation_state` بقي موثقًا |
| `modules/core/core_foundation/loky_system_registry.py` | مطابقة | نفس القيمة في سجل الكود | سطر واحد |
| `modules/core/core_foundation/loky_foundation.py` | تحسين | إزالة 160 المُثبَّت — التحقق من اتساق counts مع العدد الفعلي | 3 مواضع (تحقق + تقريران) |
| `tools/audit_feature_level.py` | تحديث | إزالة `assert len==160` المتعطل | تحقق عام + نصوص |
| `tests/test_unified_architecture.py` | تحديث | 237/160 → 238/161 | 5 أرقام |
| `tests/test_system_registry.py` | تحديث | نص حالة الدراسة الصادق الجديد | سطران |
| `tests/test_wake_word_source.py`، `test_voice_interruption_source.py`، `test_continuous_voice_source.py` | إصلاح مسار | قراءة shim مسطّح بدل التنفيذ | مسار `core_foundation/` |
| `tests/test_agent_task_lifecycle.py`، `test_task_checkpoints.py` | إصلاح مسار | نفس السبب لمجال agents | مسار `agents/` |
| `tests/test_loky_computer_agent_multimonitor.py` | تحديث | النداء في `main.py` أصبح متعدد الأسطر | نص النداء الفعلي |
| `pyproject.toml` | تكوين | F821 إيجابية كاذبة لعقد bind | 3 ملفات في per-file-ignores |

## النتائج المقاسة فعليًا (بيئة التحقق: Linux offscreen)

| الفحص | قبل | بعد |
|---|---|---|
| `pytest tests/` (بدون tray/companion الخاص بسطح المكتب) | 16 failed / 3480 passed | **3496 passed / 45 skipped / 0 failed** |
| وحدة التنبيهات (`test_proactive_engine.py`) | 13 اختبار tray تحتاج سطح مكتب حقيقي (segfault offscreen — معروف موثق) | لم يُغيَّر — يُختبر على Windows |
| وحدة companion (`test_luna_avatar_companion.py`) | بيئي offscreen (تنجح منفردة على Windows) | لم يُغيَّر |
| `ruff check .` | 165 خطأ (330 F821) على main نظيف | **All checks passed** (على ruff 0.8.6 و0.17.7) |
| Vitest (`modules/avatar3d`) | — | **24 ملفًا / 316 اختبارًا خضر** |
| بناء avatar3d | — | البناء الأخضر مستمر من الدفعة السابقة (لم يُكسر) |

## حواجز حقيقية مسجلة (لا ادعاء إكمال)

- **GitHub Actions محجوب بالكامل بالفوترة:** كل الأعمال الأخيرة تفشل في ~3
  ثوانٍ برسالة الحساب «recent account payments have failed or your spending
  limit needs to be increased» — صفر أعمال ناجحة في آخر 40 عملًا. هذا ليس فشل
  كود؛ يلزم حل الفوترة من مالك الحساب. بدائل محلية مكافئة شُغِّلت أعلاه.
- **اختبارات سطح المكتب (tray/companion/بناء Windows/قياسات RAM/FPS):** تحتاج
  جهاز Windows الفعلي وتبقى شرط `verified_complete` — لم تُدَّعَ.
- **صفر قدرة جديدة في هذه الدفعة:** هذا مقصود ومعلن؛ ترتيب الأمر التنفيذي
  يمنع البناء فوق أساس أحمر.

## ملفات التغيير (16 ملفًا)

- `data/catalogs/`: `LOKY_UNIFIED_226_MAP_AR.json`، `LOKY_SYSTEMS_60_AUDIT_AR.json`، `LOKY_SYSTEMS_60_CATALOG_AR.json`
- `docs/reports/`: `FEATURE_TRACEABILITY_MATRIX_AR.json`، `FEATURE_TRACEABILITY_MATRIX_SUMMARY_AR.md`
- `modules/core/core_foundation/`: `loky_foundation.py`، `loky_system_registry.py`
- `tools/audit_feature_level.py`، `pyproject.toml`
- `tests/`: `test_unified_architecture.py`، `test_system_registry.py`، `test_wake_word_source.py`، `test_voice_interruption_source.py`، `test_continuous_voice_source.py`، `test_agent_task_lifecycle.py`، `test_task_checkpoints.py`، `test_loky_computer_agent_multimonitor.py`

---

## ملحق 2026-12-13 — دفعة التحقق الكامل (بدون استثناء tray/companion)

الدفعة اللاحقة أزالت الاستثناءين الواردين أعلاه وشغّلت المجموعة الكاملة شاملة
`test_proactive_engine.py` (44/44) و`test_luna_avatar_companion.py` (14/14):
**3562 passed / 51 skipped / 0 failed** + Vitest 316/316 + بناء avatar3d ناجح.
الإصلاحات: حارس `isinstance(app, QApplication)` في `_ensure_tray`، تحديث
اختبارات متأخرة عن إعادة الهيكلة (هوية VEIO، جسر `bridges.py`، أوامر
`commands.py`، عقود `_now` الواعية)، إصلاح تلوث `QCoreApplication` العالمي في
`test_integration_bootstrap.py`، وإعادة توليد `CORE_DOMAIN_MAP.md` التي كانت
قديمة على `main` نفسه. التفاصيل والأرقام:
`VEIO_LAPTOP_UPSTREAM_AUDIT_AR.md` و`VEIO_LAPTOP_REPLACEMENT_MATRIX_AR.md`.
