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

> **حالة القبول الحالية**: ~~BLOCKED~~ → **متحقق منها على Windows (فرع PR #50)** — انظر قسم «نتائج التشغيل الفعلية على فرع الإصلاح» أدناه.

---

# إضافة: نتيجة run #137 النهائية + إصلاحات ما بعد الدمج (الفرع fix/veio-post-merge-critical-audit-20261204)

## النتيجة الفعلية لـrun #137 (`47348464316` — على main بعد دمج PR #49)

| الخطوة | النتيجة |
|---|---|
| validate (المجموعة الكاملة على Windows) | نجاح — **1039 اختبارًا ناجحًا** (رفع نتائج الاختبارات فشل بسبب حصة artifacts — غير حاجب) |
| PyInstaller build | نجاح |
| Required files + version check | نجاح |
| **smoke test** | **فشل** — `LUNA.exe raised an unhandled-exception dialog during startup (window title: 'Unhandled exception in script')` |
| ZIP creation / ZIP integrity / SHA256 / upload | **skipped** (بسبب فشل الـsmoke) |
| أرشيف smoke محفوظ | لا — لم يكن هناك رفع artifacts للـsmoke |

> نتيجة 1039 ناجحًا = خط أساس الاختبارات فقط، وليست إثباتًا لبدء التطبيق. السبب المصدري: عيب ملكية
> `FOUNDATION = AppFoundation()` (انظر `APPLICATION_INTEGRATION_REPORT.md`).

## إصلاحات الـworkflow في هذا الفرع (`.github/workflows/windows-build.yml`)

1. **ids لكل خطوات package**: `build_app / verify_files / smoke_test / zip_create / zip_verify / sha256 / upload_package`،
   وخطوات ZIP/SHA256/upload بـ`if: success()` (لا تُنفذ بعد فشل حقيقي — وتُدرَّج كما هي).
2. **verdict ديناميكي بالكامل**: دالة PowerShell `Get-StepVerdict(outcome)` تُرجع SUCCESS/FAILED/CANCELLED/SKIPPED/NOT RUN
   من نتيجة الخطوة الفعلية — لا قيم نجاح ثابتة أبدًا؛ فشل رفع الحزمة (حصة) يُدرج منفصلًا عن نتيجة البناء والسلامة.
3. **رفع تشخيصات غير حاجب**: خطوة `Upload smoke-test report and startup diagnostics (non-blocking)` بـ`if: always()` +
   `continue-on-error: true` + artifact `LUNA-startup-smoke-report` (retention 7، `if-no-files-found: ignore`) —
   يحفظ `LUNA-startup-smoke.txt` + `LUNA-smoke-diagnostics/` حتى بعد فشل الـsmoke.
4. لا حذف تلقائي لأرشيفات `LUNA-private-runtime-state-backup`؛ الصلاحية تبقى `contents: read` فقط.

## معيار صحة بدء حقيقي (smoke_test.ps1)

- `$StartupHealthy = $false`؛ حلقة المراقبة تفحص `audit_log.jsonl` (داخل مجلد الـsmoke المعزول) بحثًا عن
  `application_startup_complete` → `$StartupHealthy = $true`.
- بعد الحلقة: عدم بلوغ العلامة = `throw` حتى لو كانت العملية حية (لا يُعد بقاء العملية نجاحًا).
- عند فشل: يعرض `logs/startup_diagnostics.log` (من excepthook main.py المبكر) ويَنسخ إلى `LUNA-smoke-diagnostics/`:
  `startup_diagnostics.log` + `audit_log.jsonl` + `logs/loky_errors.log` قبل حذف المجلد المؤقت.
- رسالة PASS الجديدة صادقة: "reached a healthy startup state (startup marker found)".

## الحالة

- كود الـworkflow وsmoke: IMPLEMENTED + صحة YAML/PSScript محليًا.
- أدلة تشغيل كاملة (validate → build → smoke → ZIP → SHA256): **متحقق منها فعليًا** — انظر أدناه.

---

# نتائج التشغيل الفعلية على فرع الإصلاح (PR #50 — fix/veio-post-merge-critical-audit-20261204)

تاريخ التنفيذ: 2026-12-04. جميع التشغيلات على workflow `LUNA Windows validation and build` (pull_request).

| التشغيل | النتيجة | الملاحظة |
|---|---|---|
| [`47354924430`](https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/actions/runs/47354924430) | فشل الاختبارات | اختبار Qt الجديد نشر `message.completed` بدون `conversation_id`/`message_id` (كان محجوبًا خلف skip على Linux) → أُصلحت الحمولة |
| [`47356097823`](https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/actions/runs/47356097823) | فشل الاختبارات | المخطط الصارم يرفض الحقول غير المعروفة (`text`) → الحمولة أصبحت الحقلين الإلزاميين فقط |
| [`47359240139`](https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/actions/runs/47359240139) | الاختبارات ✅ / **smoke فشل — بأول تشخيص حقيقي مُلتقط** | سكربت الـ smoke (بعد إصلاح البحث التكراري + طباعة التقرير في سجل CI) كشف السبب الجذري الفعلي: `ModuleNotFoundError: No module named 'command_palette'` في `main.py` سطر 99 |
| [`47357105107`](https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/actions/runs/47357105107) | **نجاح كامل** | بعد إضافة `modules/ui` إلى `pathex` في `LUNA.spec`: 1066 اختبارًا ناجحًا، بناء ✅، ملفات/إصدار ✅، **smoke ✅ (علامة بدء صحيحة خلال 30.4 ث)**، ZIP ✅، سلامة الاستخراج ✅، SHA256 ✅؛ رفع الحزمة فشل بحصة artifacts (مُدرَج تحذيرًا منفصلًا بصدق — ZIP مُتحقق منه داخل الـrunner) |
| [`47364152997`](https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/actions/runs/47364152997) | **نجاح كامل** | تأكيد التكرار: جميع الخطوات ✅، smoke ✅ خلال 60.1 ث (متقلب قرب حافة المهلة) → رُفعت مهلة الـsmoke من 60 إلى 90 ث (commit `92238c6`) |
| [`47367156670`](https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/actions/runs/47367156670) | **نجاح كامل** | smoke ✅ "خلال 90.1 ث" — النمط (30.4/60.1/90.1 = دائمًا حافة المهلة) كشف عيبًا في السكربت نفسه: الحلقة لم تكن تخرج عند العثور على العلامة |
| [`47369089947`](https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/actions/runs/47369089947) | **نجاح كامل** | بعد إضافة `break` عند العثور على العلامة (`7522679`): **smoke ✅ خلال 4.2 ثانية فقط** — بدء التشغيل الحقيقي سريع؛ المهلة تحدّ فقط الحالات غير الصحية. هذا التشغيل هو الدليل المرجعي النهائي |

## السبب الجذري الحقيقي لفشل بدء الحزمة (دليل مُلتقط)

التشخيص من `logs/startup_diagnostics.log` داخل مجلد الـsmoke المعزول (طُبع في سجل CI عبر `Write-SmokeReportToLog`):

```text
[startup-unhandled] type=builtins.ModuleNotFoundError
message=No module named 'command_palette'
Traceback (most recent call last):
  File "main.py", line 99, in <module>
ModuleNotFoundError: No module named 'command_palette'
```

**التفسير**: `main.py` يستورد وحدات `modules/ui` (`command_palette`) عبر إدراجها في `sys.path` وقت التشغيل —
وهذا لا يتبعه التحليل الساكن لـPyInstaller. كان `MODULE_PATHS` في `LUNA.spec` يشمل core/study/learning/company فقط.
**الإصلاح**: إضافة `modules/ui` إلى `MODULE_PATHS` (commit `fd0cbf7`). هذا عيب مستقل عن عيب ملكية
`FOUNDATION`/`APP_FOUNDATION` (الذي أُصلح منفصلًا وكان يعيق التشغيل من كود المصدر أيضًا).

> ملاحظة صدق: بدء التشغيل الحقيقي للحزمة ~4 ثوانٍ (run `47369089947`)؛ الأرقام السابقة (30–90 ث) كانت
> ناتجة عن عيب حلقة المراقبة في smoke_test.ps1 (لا خروج مبكر) وليس بطء التطبيق — أُصلح في `7522679`.
> علامة `application_startup_complete` هي معيار الصحة وليس بقاء العملية. الحصة الممتلئة لـGitHub artifacts
> تمنع رفع الحزمة والتقارير كـartifacts؛ الأدلة محفوظة في سجلات التشغيل نفسها (تصميم مقصود).
