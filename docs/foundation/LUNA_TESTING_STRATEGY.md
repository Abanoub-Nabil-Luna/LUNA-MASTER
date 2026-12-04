# LUNA TESTING STRATEGY — استراتيجية الاختبار

> التاريخ: 2026-12-04 · الوضع الحالي المقاس: **943 اختبارًا ناجحًا / 0 فاشل** على فرع الأساس
> (`vibe/foundation-1edab4`, Python 3.12, headless Linux) — 879 من main + 64 من foundation.

## 1. الهرم المستهدف

| المستوى | الحالي | الهدف |
|---|---|---|
| Unit | غالبية الـ943 (دوال نقية + source-guards) | الاستمرار — كل وحدة foundation لها ملف اختبار |
| Integration | جزئي (test_study_options_end_to_end، phase-integration) | تكامل foundation مع طبقات B/C |
| API contract | عقود foundation (20+24+20 اختبارًا) | عقود مهايئات المزوّدين |
| UI | source-guards + اختبارات عقد تخطيط | offscreen Qt (CI يشغّل `QT_QPA_PLATFORM=offscreen`) |
| End-to-end | لا يوجد | سيناريوهات كاملة على Windows |
| Security | 20 اختبار صلاحيات/تسجيل | اختبارات عزل + أسرار |
| Performance | test_latency | مقاييس زمن استجابة مزوّدين |
| Windows verification | CI فقط (windows-latest) | لا يُدّعى تحقق Windows من بيئة Linux |

## 2. أسلوب المستودع المحفوظ

1. **حماية مصدر (source-guards)**: اختبارات تقرأ الشيفرة وتتحقق من أسلاك محددة — النمط السائد، يُمدَّد لكل ميزة.
2. **دوال نقية بدون QApplication**: كل منطق قابل للاختبار headless (مثل `normalize_query`/`filter_commands`).
3. **`modules/foundation/` stdlib فقط**: تُختبر بلا Qt إطلاقًا — النموذج للوحدات الجديدة.
4. **لا إضعاف اختبار فاشل** لبلوغ نتيجة ناجحة — الفشل يُصلَح أو يُوثَّق علنًا.

## 3. CI الحالي (مقاس)

- Workflow واحد: `windows-build.yml` — full tests + حزمة Windows x64 على `windows-latest`،
  مع حارس ضد تتبّع بيانات تشغيلية (`lok_data/study_data/self_improvement_data`) في git.
- **فجوة D8**: لا lint/type-check/security scan منفصلة.

## 4. خطة CI المستقبلية (تصميم)

1. workflow `quality.yml`: `ruff` (lint) + `mypy` (تحقق تدريجي بالوحدات الجديدة فقط).
2. `pip-audit` للفحص الأمني للاعتماديات.
3. `requirements-lock.txt` (D7) لتثبيت مُعاد إنتاجه.
4. فصل مهمة اختبارات سريعة (Linux) عن بناء الحزمة (Windows) لتقليل زمن الملاحظات.

## 5. أوامر التشغيل المرجعية

```bash
PYTHONPATH=".:modules/core:modules/study:modules/learning:modules/ui:modules/company" \
  python3 -m pytest tests/ -q -p no:cacheprovider
python3 -m py_compile modules/foundation/*.py
```

آخر تنفيذ فعلي: 2026-12-04 — `943 passed in 43.53s`.
