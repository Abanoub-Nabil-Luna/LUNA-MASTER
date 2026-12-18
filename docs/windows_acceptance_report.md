# تقرير قبول Windows الفعلي — LUNA-MASTER (VEIO)

- **التاريخ:** 2026-12-17 (تشغيل فعلي على جهاز Windows محلي)
- **المنفّذ:** جلسة قبول آلية (Mistral Vibe) بحساب Abanoub-Nabil-Luna فقط
- **الفرع:** `test/windows-acceptance` (أُنشئ من main@`fc94d3a4` — دمج PR #462)
- **نسخة الفحص المحلية:** `C:/Users/abano/LUNA_MASTER_dev` — `master@b3e434ba` (منحرفة عن main، انظر §9)
- **المنصة:** Windows + Python 3.14.10 + PySide6 6.12.0 + pytest 9.2.0 + ruff 0.17.4
- **الواجهة:** offscreen حصرًا (`QT_QPA_PLATFORM=offscreen`) — لم تُفتح أي نافذة حقيقية
- **قاعدة الأدلة:** كل رقم أدناه من ناتج تشغيل فعلي محفوظ محليًا؛ لا اعتماد على README ولا تقارير قديمة.

---

## 1) جدول الحُكم النهائي لكل منطقة

| # | المنطقة | الحكم | الدليل |
|---|---------|-------|--------|
| 1 | ترجمة الكود (compileall) | **PASS** | §3.1 |
| 2 | الفحص الثابت (ruff) | **PASS** | §3.2 |
| 3 | مجموعة الاختبارات (pytest كامل) | **FAIL** (موثق كما هو) | §3.3 |
| 4 | إقلاع التطبيق offscreen (بعد إصلاحاتنا) | **PASS** — قبلها **FAIL** حقيقي في main | §4، §5 |
| 5 | ملاحة الصفحات عبر rail (10 أزرار) | **PASS** 10/10 | §4.2 |
| 6 | Projects / الذاكرة الدلالية | **PASS** (بناء + ملاحة) مع إصلاح ترتيب ربط | §4.2، §5.2 |
| 7 | Agents | **PASS** (وصول فعلي عبر rail → تبويب الإدارة) | §4.2 |
| 8 | مزوّدات DeepSeek/Gemini | **BLOCKED** — لا مفاتيح على الجهاز | §6 |
| 9 | Files / Study | **PARTIAL/FAIL محليًا** — حزمة fsrs مفقودة + مسارات مفقودة | §3.3، §6 |
| 10 | Plugins / OAuth | **BLOCKED** (يتطلب بيانات مزود خارجية) — مركز التطبيقات يُبنى | §6 |
| 11 | Avatar | **PASS** بعد إصلاح `_clamp` — قبلها انهيار كل إطار (1792 خطأ) | §5.1 |
| 12 | Voice / Media | **PARTIAL** — الحزم تُحمّل (FFmpeg 9.0.1, sounddevice)؛ اختبار أجهزة صوت حقيقية = BLOCKED | §6 |
| 13 | Observability | **PASS** — سجل التشخيص fail-closed التقط 1792 خطأ حقيقيًا | §5.1 |
| 14 | الأمن | **PARTIAL PASS** — لا أسرار في الدفع، الملف الممنوع لم يُمَس؛ فحص شامل خارج النطاق | §8 |
| 15 | الأداء | **PASS (قياسات)** — انظر الأرقام | §7 |
| 16 | التغليف (Build/EXE) | **BLOCKED محليًا** — main@#476 يزعم نجاح البناء على الـCI | §6 |
| 17 | CI | **BLOCKED محليًا** — 8 workflows موجودة على main؛ التشغيل يحتاج runners | §6 |

---

## 2) بيئة التشغيل والقيود

```text
OS        : Windows (Git Bash; الأوامر عبر tools.process.start مع cwd=C:/Users/abano/LUNA_MASTER_dev)
Python    : 3.14.10
PySide6   : 6.12.0 (Qt multimedia FFmpeg 9.0.1 LGPL)
pytest    : 9.2.0
ruff      : 0.17.4
UI        : QT_QPA_PLATFORM=offscreen في كل التشغيلات — صفر نوافذ حقيقية
حساب GitHub: Abanoub-Nabil-Luna فقط (connector مُصادق)
```

قواعد التزمت بها: لا دمج في main، لا إغلاق PRs، لا تخفي فشل (الفشل موثق بأرقامه)،
`modules/core/integrations/luna_integrations.py` (تحت PR #462) **لم يُمَس** — تحقق: كوميت الإصلاح `2f5c1175` لا يتضمنه.

---

## 3) الفحوص الثابتة ومجموعة الاختبارات

### 3.1 ترجمة الكود — PASS
```bash
python -X utf8 -m compileall -q modules apps tools scripts tests evals control_tower
# exit code 0
```

### 3.2 ruff — PASS
```bash
python -X utf8 -m ruff check .
# الناتج: All checks passed!  (exit 0)
```

### 3.3 pytest كامل — FAIL (موثق كما هو، بلا أي تخفيف)
```bash
python -X utf8 -m pytest -q --tb=line --continue-on-collection-errors
# زمن التشغيل ~9 ساعات | exit code 1
```
النتيجة الرقمية: **5561 passed / 108 failed / 47 skipped / 11 collection errors**.

توزيع الـ108 فشل (من `.acceptance_tmp/failures.txt`):
| العنقود | العدد | السبب الجذري المرجّح |
|---------|-------|----------------------|
| avatar | 46 | ملفات vendored/أصول مفقودة في النسخة المحلية المنحرفة + `luna_vrm_renderer` (FileNotFoundError) |
| skills/catalogs | 13 | كتالوجات مفقودة محليًا |
| study/fsrs | 12 | حزمة `fsrs` غير مثبتة على الجهاز |
| متفرقات | 34 | خليط: FileNotFoundError لملفات موجودة على main ومفقودة محليًا (مثل `modules.ui.accessibility`، `loky_group2`، `lok_brand`) + إخفاقات وظيفية تحتاج تحقيقًا على شجرة main كاملة (nav_contract، frost_home، provider registry، multi_provider_team) |
| voice/audio، memory، vision | 3 | متفرقات |

**الـ11 collection errors:** كلها سببها الانحراف المحلي (ملفات موجودة على main ومفقودة محليًا؛ أُثبت بمحاولة إقلاع محتوى main محليًا — §9) + `hypothesis` كانت مفقودة وثُبّتت (6.177.1) أثناء الجلسة.

> تنبيه صدق: هذه الأرقام من النسخة المحلية المنحرفة (`master@b3e434ba`)، لا من شجرة main الكاملة. النسبة الكبيرة من الفشل تفسرها ملفات مفقودة محليًا (انظر §9)، لكن **لا يُدّعى PASS لأي اختبار لم يُشغّل فعليًا على شجرة كاملة**.

---

## 4) إقلاع التطبيق الحقيقي offscreen — بعد الإصلاحات

### 4.1 probe v2 — بناء النافذة + حلقة الأحداث (ناتج JSON كامل)
```bash
QT_QPA_PLATFORM=offscreen python -X utf8 -u .acceptance_tmp/boot_probe2.py
```
```json
{"ok": true, "phase": "done", "probe_version": 2,
 "loop_alive_at_3s": true,
 "window_class": "QWidget", "window_visible": true,
 "window_geometry": [2, 2, 796, 796],
 "pages_count": 4,
 "page_names": ["dashboardPage:QWidget", "projectsPage:ProjectsWorkspacePage",
                "chatPage:QWidget", ":QWidget"],
 "rss_mb": 209.7, "total_to_nav_s": 12.42, "nav_duration_s": 0.95,
 "ui_build_to_exec_s": 8.48}
```
كل الصفحات الأربع نُقل إليها فعليًا (`setCurrentIndex` + `processEvents`) بنجاح وبُدِيَت مرئية.

### 4.2 probe v3 — نقر حقيقي لكل أزرار rail العشرة (ناتج JSON كامل)
```bash
QT_QPA_PLATFORM=offscreen python -X utf8 -u .acceptance_tmp/boot_probe3.py
```
النتيجة: **10/10 أزرار تعمل بلا أي استثناء** (`slot_errors: []`)، وكل وجهة تصل لصفحة/تبويب فعلي مرئي:

| الزر | الصفحة الناتجة (stack index) | تبويب الإعدادات |
|------|------------------------------|-----------------|
| Home | dashboardPage (0) | — |
| Chat | chatPage (2) | — |
| Projects | projectsPage (1) | — |
| Agents | صفحة الإعدادات (3) + "إدارة VEIO" | 3 |
| Memory | صفحة الإعدادات (3) | 3 |
| Study | chatPage (2) — سلوك التصميم الحالي | 3 |
| Voice | صفحة الإعدادات (3) + "الصوت" | 1 |
| Files | chatPage (2) — سلوك التصميم الحالي | 1 |
| Vision | chatPage (2) — سلوك التصميم الحالي | 1 |
| Settings | صفحة الإعدادات (3) | 1 |

بالإضافة: `open_features_center(embedded=True)` و`open_integrations_center(embedded=True)` → **opened-ok** (بعد إصلاح الربط المبكر — §5.3). RSS بعد الملاحة: **217.3 MB**، `ui_build_to_exec_s=13.17`، الإجمالي حتى نهاية الملاحة `22.28s`.

ملاحظات Qt التجميلية المرصودة (لا توقف الإقلاع، موثقة للمالك):
`QPropertyAnimation: non-existing property opacity`، `QLayout::parentWidget` المتكرر، وتحذير مجلد خطوط PySide6 offscreen.

---

## 5) عيوب حقيقية في main — اكتُشفت وأُصلحت في هذا الفرع

**كوميت الإصلاح: `2f5c117532b406092a06638991d377a19f0f5919`** على `test/windows-acceptance`
(ملفان: `main.py` و`modules/core/core_vision/lok_visual_avatar.py` — لا غير).

### 5.1 علة `_clamp` في محرك الأفاتار — FAIL قبل / PASS بعد
- **قبل:** `logs/startup_diagnostics.log` (625KB) يوثق **1792** خطأ متكررًا كل إطار:
```text
[startup-unhandled] type=builtins.TypeError
  File "modules\core\core_vision\lok_visual_avatar.py", line 1402, in _animate
    self._apply_behavior_frame(self._pose, self._behavior_frame)
  File "...lok_visual_avatar.py", line 1317, in _apply_behavior_frame
    speech_energy = _clamp(body.get("speech_energy", 0.0))
TypeError: _clamp() missing 2 required positional arguments: 'low' and 'high'
```
- التعريف `def _clamp(value, low, high)` (سطر 41) يطلب 3 وسائط؛ 7 استدعاءات بوسيطة واحدة في الأسطر **1317، 1318، 1320، 1325، 1357، 1358، 1359**.
- **بعد:** إضافة الحدود `(0.0, 1.0)` للسبعة (تطابق السطر 141 `p.eq = tuple(_clamp(v, 0.0, 1.0) ...)`).
- **إثبات حسابي أن التغيير فقط هو الإصلاح:** حجم main 62,355 بايت + 70 بايت (7 × ", 0.0, 1.0") = 62,425 = حجم نسختنا بعد تطبيع LF بالضبط؛ وdiff الكوميت على GitHub: **+7/−7 أسطر بالضبط**.
- بعد الإصلاح: كل boot probes (~3 إقلاعات كاملة + دقائق من ticks الأفاتار) بـ**صفر** أخطاء `_clamp`.

### 5.2 علة ترتيب الربط: `refresh_semantic_memory_page()` قبل ربط خدماتها
في main.py على main: الاستدعاء العلوي الأول عند السطر **8184** بينما الربط `_bind_semantic_memory_page_services` عند السطر **9413** — الوحدة تقرأ خدماتها (None) وقت التنفيذ.
**الإثبات الحي المعزول** (على وحدة **متطابقة الـblob مع main** `d0b6e425`):
```text
A-BEFORE-BIND: CRASH AttributeError: 'NoneType' object has no attribute 'clear'
A-AFTER-BIND : OK (items=1)   ← بعد نفس الربط الذي ينفذه main.py
```
الإصلاح: نقل كتلة الربط إلى قبل أول refresh (+5 أسطر شرح). 

### 5.3 المراكز المضمّنة تُبنى قبل ربط خدماتها
`open_features_center(embedded=True)` عند السطر 8789 و`open_integrations_center(embedded=True)` عند 8807، بينما الربط النهائي عند 9368/9400 — نفس نمط 5.2 (عقد `REQUIRED` في `feature_centers.py` — **متطابقة الـblob مع main** `8489303`).
الإصلاح: دالة `_prebind_center_services(bind_fn)` تمرر القيم المعرفة فعلًا (وNone للبقية) والربط النهائي لاحقًا يستكمل قبل أي تفاعل — العقد fail-closed للوحدات بلا أي تعديل فيها. محمي بـ`getattr(module, 'REQUIRED', None)`.
النتيجة العملية: في probe v3 المركزان **opened-ok**.

### 5.4 `window.showMaximized()` قبل كل الروابط
كان الاستدعاء عند السطر 9306 قبل كتل ربط الخدمات (9368+) فيطلق eventFilters تقرأ أسماء غير مربوطة. نُقل إلى بعد كل الروابط مباشرة (قبل `install_accessibility_autolabeler`).

### إجمالي diff `main.py` مقابل نسخة main الحالية (`41d210cf` → `3c1d2eaf`): +38/−9
> ملاحظة شفافية: diff الكوميت على GitHub يظهر `main.py` بـ+106/−40 لأن الفرع قُطع من `fc94d3a4` قبل دمج PR #469–#476 التي عدّلت main.py؛ دفعتنا تعيد محاذاة الملف مع main الحالية **+** الإصلاحات. الدمج الثلاثي نظيف لأن تغييرات main محتواة حرفيًا في نسختنا (F = main@head + إصلاحات، بُنيت من الـblob 41d210cf لرأس main الحالي `56bf81865e`).

---

## 6) ما يحتاج موارد خارجية (BLOCKED هنا — مع طريقة الاختبار عند توفرها)

| البند | ما ينقص | طريقة الاختبار عندما يتوفر |
|------|---------|---------------------------|
| DeepSeek | مفتاح `DEEPSEEK_API_KEY` | ضع المفتاح في `.env` → شارة الـdashboard تتحول لـ"API CONFIGURED" (المنطق اشتغل فعليًا في الprobe وعكس حالة "SETUP NEEDED" الصحيحة بلا مفتاح) → `settings_deepseek_probe_button` → محادثة فعلية |
| Gemini | مفتاح `GEMINI_API_KEY` | `select_chat_provider` → تكرار المسار أعلاه؛ اختبار `test_multi_provider_team::test_availability_reports_each_role_provider` (يفشل محليًا ويرجّح الحاجة لمفاتيح/شجرة كاملة) |
| OAuth / Plugins | بيانات مزود OAuth + redirect URIs | مركز التطبيقات يُبنى فعليًا (`open_apps_center` في الإقلاع)؛ التفويض الفعلي يحتاج تطبيقًا مسجلًا لدى المزود |
| Voice حقيقي | ميكروفون/سماعات | الوحدات تُحمّل (sounddevice 346.6ms self، FFmpeg 9.0.1)؛ اختبار wake-word والتسجيل يحتاج أجهزة فعلية |
| Vision حقيقي | شاشة/كاميرا أو مفاتيح | `GeminiVision/LocalVision` مستوردة؛ التشغيل الفعلي يحتاج مفتاحًا أو شاشة |
| التغليف | وقت build + أدوات | main@head (PR #476) يوثق: "VEIO.exe 20MB, dist 965.5MB, exe boots" — **لم يُعاد التحقق منه هنا** |
| CI | GitHub runners | 8 workflows على main: quality-gates, security-scan, windows-build, promptfoo-evals, avatar-attractor-preflight, browser-live-moodle, regen-expansion, android-companion — دفع الفرع قد يشغّلها تلقائيًا |
| fsrs (Study) | `pip install fsrs` | 12 فشل اختبارات study/fsrs محليًا |
| خطوط offscreen | حزمة خطوط PySide6 | تحذير `QFontDatabase` — تجميلي |

---

## 7) قياسات الأداء (تشغيل فعلي)

### 7.1 زمن استيراد الوحدات عند الإقلاع — `python -X utf8 -X importtime`
(أثناء إقلاع كامل offscreen؛ 948 وحدة؛ مجموع self ≈ **35.07s** موزعة على كامل الاستيراد)

أهم الوحدات تراكميًا (cumulative):
| الوحدة | الزمن |
|--------|-------|
| groq | 2164.4ms |
| groq.types | 2047.7ms |
| groq.types.model | 1885.2ms |
| faster_whisper | 1461.2ms |
| faster_whisper.audio | 1143.1ms |
| numpy | 767.3ms |
| groq._types | 621.1ms |
| httpx | 536.6ms |
| luna_avatar_display | 453.1ms |
| sounddevice | 407.0ms |
| av | 370.2ms |
| pydantic (+fields) | 356.0ms |
| PySide6.QtWidgets | 315.1ms |

أعلى self-time: sounddevice 346.6ms، pydantic_core.core_schema 195.4ms، lok_visual_avatar 155.7ms، groq._compat 139.3ms.
**الفرصة الأكبر لتحسين الإقلاع:** groq (~2.2s) وfaster_whisper (~1.5s) — استيراد كسول عند أول استخدام.

### 7.2 ذاكرة العملية (RSS)
بعد الإقلاع + ملاحة كاملة: **209.7 → 217.3 MB** (probes v2/v3، psutil).

### 7.3 زمن فتح النافذة (بناء UI حتى دخول حلقة الأحداث، offscreen)
- probe v2: **8.48s** — probe v3: **13.17s** — probe importtime: ~14.5s (حِمل قياس الاستيراد).
- ملاحة rail كاملة (10 أزرار): **0.95s** صافي (v2) حتى ~8s مع فتح المركزين (v3).

---

## 8) الأمن — ما تم والما لم يتم

- **تم:** لا أسرار ولا مفاتيح في أي ملف مُدفع (محتوى الكوميت `2f5c1175` = main.py + lok_visual_avatar.py فقط، وكلاهما من شجرة main + إصلاحات موثقة). الملف الممنوع `modules/core/integrations/luna_integrations.py` **لم يُعدّل ولا يُدفع** (تحقق من قائمة ملفات الكوميت: ملفان فقط). شارة الخصوصية/dashboard تعكس عدم ضبط المفاتيح بدل تسريب أي شيء.
- **لم يتم (BLOCKED):** فحص أمني شامل (security-scan.yml يعمل على الـCI)، اختبار تخزين بيانات الاعتماد الفعلي (اختبار `test_app_credentials` من الفاشلين محليًا — يحتاج شجرة كاملة).

---

## 9) الإفصاح الكامل عن الانحراف المحلي (يحدّ من تعميم النتائج)

النسخة المحلية `master@b3e434ba` منحرفة عن `main@56bf81865e`:
1. **ملفات موجودة على main ومفقودة محليًا** (أثبتها إقلاع محتوى main محليًا):
   `ModuleNotFoundError: No module named 'modules.ui.accessibility'` (blob `6a929347`، 20,962B على main)، كذلك `loky_group2`، `lok_brand` — لذلك **لا يمكن إقلاع محتوى main كاملًا على هذه النسخة المحلية**، وكل نتائج الإقلاع (§4) على النسخة المحلية بعد استعادة الملفين المفقودين المُشار إليهما بالشيمات.
2. **مقارنات blob محلي ↔ main@head** (git hash-object ↔ GitHub API):
   | الملف | محلي | main@head | الحكم |
   |-------|------|-----------|-------|
   | main.py | `3c1d2eaf` (بعد الإصلاح) | `41d210cf` | يختلف بالإصلاحات فقط (+38/−9) |
   | modules/ui/semantic_memory_page.py | `d0b6e425` | `d0b6e425` | **مطابق** → PROOF A صالح لـmain |
   | modules/ui/feature_centers.py | `8489303` | `8489303` | **مطابق** |
   | modules/ui/integrations_center.py | `4b2668c4` (10,173B) | `280e90aa` (10,482B) | يختلف — الإصلاح دفاعي (`getattr`) |
   | modules/ui/i18n.py | 52,817B | 407,227B | **مختلف جذريًا — لم يُدفع** (main.py على main لا يستدعي `active_language` — رقعة محلية فقط) |
   | modules/core/core_vision/lok_visual_avatar.py | `bb30031c` (62,425B) | `704ec963` (62,355B) | يختلف بـ70 بايت = الإصلاح بالضبط |
   | modules/core/core_vision/luna_avatar_display.py | 36,864B | 36,079B | مختلف (CRLF محلي) — **أُسقط من الدفع** |
3. ملفات محلية معدّلة **لم تُدفع** (عمل محلي منحرف): group_features.json، luna_agent_teams.py، veio_durable_runner.py، veio_task_board.py، events.py، veio_background_host.py، **luna_integrations.py (ممنوع بقرار المالك — PR #462)**.

---

## 10) إعادة إنتاج كل دليل (أوامر حرفية)

```bash
# الثابت
python -X utf8 -m compileall -q modules apps tools scripts tests evals control_tower
python -X utf8 -m ruff check .
python -X utf8 -m pytest -q --tb=line --continue-on-collection-errors   # ~9 ساعات

# الإقلاع offscreen + الملاحة (السكربتات محفوظة في .acceptance_tmp/ محليًا فقط)
QT_QPA_PLATFORM=offscreen python -X utf8 -u .acceptance_tmp/boot_probe2.py
QT_QPA_PLATFORM=offscreen python -X utf8 -u .acceptance_tmp/boot_probe3.py

# الأداء
python -X utf8 -u -X importtime .acceptance_tmp/boot_probe2.py \
  1> importtime_boot.json 2> importtime.log

# إثبات علة الربط الدلالي (معزول، وحدة مطابقة لـmain)
python -X utf8 .acceptance_tmp/proof_ab.py   # A-BEFORE-BIND: CRASH / A-AFTER-BIND: OK
```

## 11) سجل النزاهة
- لا PASS بدون ناتج تشغيل مرفق في هذا الملف.
- الفشل الحقيقي (108 pytest، 11 collection) موثق بأرقامه دون تخفيف.
- كل تعديل في هذا الفرع على نسخة main الرسمية الحالية (`41d210cf`) — لا انحرافات محلية تسربت (تحقق حسابي بالبايت + diff الكوميت على GitHub).
- الملفات المؤقتة المحلية (`.acceptance_tmp/`، `main_acceptance_*.py`) **غير مرفوعة** وستُمسح بعد فتح PR.
