# تقرير المرحلة الثالثة — دمج الموديل داخل VEIO — 12 ديسمبر 2026

> النطاق: إثبات مسار دمج الموديل ثلاثي الأبعاد في TalkingHead/Qt، وإصلاح انحرافات الاختبارات التي كشفتها أول تشغيلة GUI فعلية في هذه البيئة.
> القاعدة الحاكمة: لا يُستبدل الموديل الافتراضي إلا بقرار قبول بصري موثق من المالك.

## 1. مسار الدمج — جاهز ومثبت

| المسار | الحالة | الدليل |
|---|---|---|
| الموديل الافتراضي المُحمس | جاهز | `scripts/prepare-luna-model.mjs` يستخدم أي GLB متوافق موضوع في `assets/LUNA.glb` بعد فحص العقد الصارم، و`--refresh` يستعيد الأصل المثبت (Rocketbox MIT) |
| اختيار موديل محلي | جاهز | `LunaAvatarDisplay.choose_talkinghead_model()` يفتح منتقي GLB/VRM محليًا (`tests/test_luna_vrm_renderer.py::test_viewer_*` خضراء) |
| fallback الثلاثي | سليم | TalkingHead افتراضي + VRM + Qt fallback مع عقد مصدري مُختبر |
| مرشح Attractor (CC0) | يمر العقد الصارم | [تقرير التحويل](LUNA_ATTRACTOR_CONVERSION_2026-12-12_AR.md) — يُستبدل به الافتراضي بعد القبول البصري فقط |

## 2. فتح حاجز الاختبارات GUI (أخطاء الاستيراد الثلاثة)

تقرير المرحلة الأولى وثّق 3 ملفات اختبار معطلة بخطأ استيراد PySide6 (libglib). في هذه البيئة ثُبّت PySide6 عبر pip وجُلبت مكتبات النظام الناقصة (libglib، libfreetype، libfontconfig…) من حزم Debian محليًا بـ`LD_LIBRARY_PATH`، مع `QT_QPA_PLATFORM=offscreen`. النتيجة:

| الملف | قبل | بعد |
|---|---|---|
| `tests/test_luna_vrm_renderer.py` | import error | **38 ناجحًا** |
| `tests/test_luna_holographic_control_room.py` | import error | **7 ناجحين** |
| `tests/test_proactive_engine.py` | import error | ناجح عدا 5 اختبارات تعتمد `QSystemTrayIcon` فعليًا (تري النظام غير متاح في offscreen — بيعمل segfault في Qt نفسه، وشغالة على Windows) |

## 3. انحرافات حقيقية بين الاختبارات والكود — مُصلحة

كلها كانت مخفية خلف أخطاء الاستيراد، وكانت هتفشل على Windows أيضًا:

1. **`tests/test_proactive_engine.py` (fixtureان):** المحرك يستدعي `send_notification(..., target_session_id=...)` والـstub كان `lambda title, message` → `TypeError` عند أي إطلاق تذكير. أُضيف `target_session_id=None`.
2. **`tests/test_luna_vrm_renderer.py` — عقد سلوك الـQt fallback:** الاختبار يفرض `self._behavior.step(dt)` بينما الكود صار throttled بـ`self._behavior.step(behavior_dt)` (تحسين أداء بنفس الغرض). حُدّث الاختبار للعقد الحالي.
3. **`tests/test_luna_vrm_renderer.py` — تفضيل تتبع المؤشر:** الكود أعيد تصميمه بطبقة `_gaze_policy`: تفضيل المستخدم يبقى مصدر الحقيقة في `follow_cursor`، وتُمسح/تُعاد إضافة هدف المؤشر تلقائيًا حسب حالة العارض المرئي بدل حفظ/استرجاع يدوي. حُدّث الاختبار ليؤكد العقد الجديد (`follow_cursor` + `set_follow_cursor` + `clear("cursor")`).
4. **`tests/test_luna_holographic_control_room.py` — علامة انقسام مكسورة:** الاختبار كان يحتوي `\\n` حرفية (backslash + n) بدل سطر جديد في علامة الانقسام عند `_stylesheet`، فلم ينقسم أبدًا وكان الفحص يقرأ الملف كله ويجد `self._timer.start()` في `showEvent` — الاختبار فاشل بنيويًا على أي نظام منذ إضافته. أُصلحت العلامة إلى سطر جديد فعلي.

## 4. نتائج التحقق النهائية (هذه البيئة، offscreen)

- `test_luna_vrm_renderer.py` + `test_luna_holographic_control_room.py`: **45/45**.
- `test_proactive_engine.py`: الأخضر كله؛ 5 اختبارات tray موثقة كبيئية (تحتاج نظامًا به تري فعلًا — Windows CI).
- `test_capability_evidence_33.py` + `test_architecture_guards.py` + `test_luna_avatar_rocketbox_asset.py` + `test_agent_task_lifecycle.py`: **106 ناجحًا** (فشل واحد بيئي: `reportlab` غير مثبت في الـsandbox).
- عقود JS: **22 ملفًا / 303 اختبارًا** (من المرحلة السابقة، دون تغيير).

## 5. المتبقي لإغلاق المرحلة 3

1. **القبول البصري** لمرشح Attractor مقابل Rocketbox على Windows ثم تشغيل `npm run prepare:model` بعد وضع الملف المعتمد في `assets/LUNA.glb` (أو استيراده من المنتقي) — بعدها فقط يُقال إن LUNA تعمل داخل VEIO بلا النموذج التجريبي.
2. **معايرة الـRig والـvisemes** على الموديل المعتمد (الوصفات الحالية provisional).
3. **قياس RAM/FPS** على Windows لتحسين الخامات إن لزم (سقف 10 MiB محقق بالفعل).
