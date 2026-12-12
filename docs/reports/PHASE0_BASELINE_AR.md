# تقرير خط الأساس — المرحلة صفر من خطة تطوير VEIO

> التاريخ: 2026-12-13 (تاريخ إنشاء التقرير). المرجع: خطة تطوير وتحسين مشروع VEIO.
> الغرض: تثبيت حالة المشروع قبل أي تعديل، ليكون مرجع المقارنة لكل مراحل التنفيذ.

## 1. المستودع والمرجع المُراجَع

| البند | القيمة |
|---|---|
| المستودع | `Abanoub-Nabil-Luna/LUNA-MASTER` (خاص) |
| الفرع الذي تُقاس منه المرحلة | `main` عند Commit `55a7b47` («Merge pull request #148 … attractor-mechanic-conversion-plan-20261211-v2») |
| شكل التاريخ | استنساخ ضحل (depth 1) — التاريخ الأقدم خارج نطاق قياس هذه المرحلة |

## 2. أعداد الملفات والأسطر (باستثناء `third_party/` و`.git/`)

| المؤشر | القيمة |
|---|---|
| ملفات Python | 1,100 |
| أسطر Python | 419,351 |
| أكبر ملف | `main.py` — 11,728 سطرًا |
| ملفات اختبار في `tests/` | 249 ملف `test_*.py` (+ `conftest.py` و`study_harness.py` و`README.md`) |
| وحدات `modules/core/` | 155 ملف `.py` (بلا حزم فرعية) |
| ملفات متطلبات | 15 ملف `requirements*.txt` |
| اعتماديات مباشرة في `requirements.txt` | 22 سطر إدخال |

## 3. نتائج الاختبارات الموثقة قبل هذه المرحلة

- آخر نجاح موثق في `README.md`: **1,157/1,157 في PR #62 (2026-12-05)**.
- تشغيلات `main` يوم 2026-12-06 انتهت قبل تنفيذ أي خطوة اختبار (لم يُخصص Runner) — لا تُحسب نجاحًا أو فشلًا.
- **إخلاء صادق لهذه المرحلة:** بيئة إعداد التقرير Linux وليست Windows؛ لم يُعَد تشغيل السلسلة الكاملة 1,157 اختبارًا هنا، وأي تشغيل جزئي محلي لا يُعتبر بديلًا عن سلسلة Windows الكاملة في CI. اختبارات المرحلة الأولى الجديدة تُضاف إلى سلسلة CI نفسها دون تعديل السلوك القائم.

## 4. حصر المكونات الرئيسية والاعتماديات

- **نقطة التشغيل:** `main.py` (PySide6، Workers بـ QThread، صوت عبر sounddevice، تفريغ اختياري عبر faster-whisper).
- **مركز التحكم:** `control_tower_app.py` (802 سطرًا) و`control_tower_cli.py` و`test_control_tower.py` في الجذر.
- **الوحدات:** `modules/{core,study,learning,ui,company,foundation,integration,vision,voice,avatar3d}` — تصنيف البادئات داخل `core`: `lok_*`، `loky_*`، `luna_*`، `veio_*` (أربعة عصور تسمية).
- **التأسيس:** `modules/foundation/` — `permissions.py` (بوابة الصلاحيات المركزية: RISK_LEVELS + ApprovalManager + PermissionManager)، `config.py`، `contracts.py`، `outbound_guard.py`، `logging_setup.py`، `db_migrations.py`، `events.py`، `registry.py`، `tasks.py`.
- **بوابة التشغيل المركزية:** `luna_gate.py` في `modules/core` (تُهيَّأ عبر `configure(None)` في `tests/conftest.py` لعزل الحالة).
- **التصميم:** `luna_design/{themes,qss,tokens,glass,banner,motion,external}.py`.
- **الاعتماديات المباشرة (22):** PySide6، psutil، sounddevice، python-dotenv، groq، faster-whisper، pypdf، python-docx، openpyxl، python-pptx، reportlab، Pillow، arabic-reshaper، python-bidi، yt-dlp، sympy، pyautogui، qrcode[pil]، numpy، requests، mcp (مثبَّت على `==2.3.0` وحده)، PyYAML.
- **ملفات متطلبات الاختيارية/التخصصية (14 إضافيًا):** all، desktop، dev، docling، livekit، optional، pipecat، plugin-runtime، plugin-verification، qwencleo، realtimestt، voice-gateway، voice-stack، voicetut.
- **CI:** ثلاث workflows — `windows-build.yml` (اختبار كامل + بناء Windows)، `browser-live-moodle.yml`، `promptfoo-evals.yml`.

## 5. مواطن معروفة من المراجعة (تُعالج في مراحل لاحقة، لا في هذه)

1. `main.py` = 11,728 سطرًا (تفكيك: المرحلة الثالثة).
2. `modules/core` مسطح بـ 155 ملفًا (تنظيم: المرحلة الثالثة).
3. لا `pyproject.toml` ولا lint — يُعالج في **المرحلة الأولى** من هذا الفرع.
4. أربعة بادئات تسمية (توحيد: المرحلة الرابعة).
5. `loky_group1..13` بأسماء رقمية (المرحلة الثالثة).
6. لا فحص أسرار في CI — يُعالج في **المرحلة الأولى**.
7. لا قياس تغطية — يُعالج في **المرحلة الأولى**.
8. `third_party/` ≈ 46MB داخل الشجرة (المرحلة الخامسة).
9. CI على Windows فقط (المرحلة الخامسة).
10. تنظيف الأسرار موزع في 4+ مواضع بأنماط مختلفة (توحيد: المرحلة الثانية).

## 6. قاعدة المقارنة

كل مرحلة قادمة تُقارن بهذه الأرقام: أعداد الملفات/الأسطر/الاختبارات يجب ألا تنقص أي ميزة قائمة، وأي انحراف بين هذا التقرير وتقارير سابقة (مثل أرقام 1,157 اختبارًا) يُحل قبل قرارات نقل أو حذف — الانحراف المتوقع الآن (249 ملف اختبار في الشجرة مقابل «1,157 اختبارًا ناجحًا» موثقًا) طبيعي لأن العدد 1,157 هو عدد الحالات (test cases) لا الملفات، وهو قابل للتحقق فقط عبر تشغيل CI الكامل على Windows.
