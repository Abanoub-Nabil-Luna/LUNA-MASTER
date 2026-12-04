# CI_AND_WINDOWS_BUILD_REPORT — تقرير إصلاح خط Windows CI

> الحالة: IMPLEMENTED (السير المصحح) / BLOCKED (أدلة تشغيل كاملة على الفرع حتى الدفع)

## 1. ما وجدناه (pre-flight)

| Run | النتيجة | السبب |
|---|---|---|
| `47310093471` (PR #47) | فشل | `Upload test results: failure` — حصة artifacts ممتلئة؛ كل خطوات البناء اللاحقة skipped |
| `47333297965` (PR #48) | فشل | نفسه (896 ثم 943 اختبارًا نجحوا لكن الرفع حجب البناء) |
| `47338102710` | فشل | نفسه |

**الاستنتاج**: نجاح الاختبارات في تلك الـruns لا يُعد نجاح بناء Windows — لم يُنفَّذ PyInstaller ولا فحص الحزمة ولا smoke test إطلاقًا.

## 2. الإصلاح (تثبيت `1631654` — إعادة كتابة `.github/workflows/windows-build.yml`)

1. **فصل مهمتين**: `validate` (المجموعة الكاملة على Windows، offscreen Qt) ثم `package` (`needs: validate` — بناء PyInstaller + فحص الملفات المطلوبة + فحص توافق الإصدار + smoke test + ZIP + استخراج وتحقق سلامة + SHA256).
2. **رفع التقارير التشخيصية غير الحاجب**: `continue-on-error: true` + retention 7 أيام — فشل حصة artifacts لا يوقف البناء ولا يخفي فشل اختبار.
3. **حذف خطوة `Delete temporary runtime-state backup artifacts` بالكامل** — لا حذف تاريخي/تلقائي لأرشيفات `LUNA-private-runtime-state-backup` (بيانات مستخدم محتملة — الحفاظ عليها إلزامي).
4. **أقل صلاحية**: `permissions: contents: read` فقط — أُلغي `actions: write` الذي كان مطلوبًا فقط للحذف.
5. **خطوة `Report packaging verdict`**: تكتب GITHUB_STEP_SUMMARY تميّز صراحةً بين: نجاح البناء/التحقق/الـsmoke (فشل حقيقي يبقى فشلًا) ونجاح رفع الحزمة (فشل رفع لا يقلب نتيجة البناء).
6. لا `continue-on-error` شامل: فشل الاختبارات يوقف كل شيء، وفشل البناء/التحقق/الـsmoke يبقى فشلًا مرئيًا.

## 3. الأدلة المطلوبة من تشغيل الفرع

عند دفع الفرع وتشغيل السير على `vibe/prep-veio-1edab4` يجب توثيق كل خطوة:
validate (عدد الاختبارات على Windows) → PyInstaller install → build → required files → version check → smoke → zip → extract/verify → SHA256 → upload (غير حاجب).

> **حالة القبول الحالية**: BLOCKED حتى يُشغَّل السير المصحح فعليًا؛ رابط التشغيل يُضاف هنا بعد الدفع.
