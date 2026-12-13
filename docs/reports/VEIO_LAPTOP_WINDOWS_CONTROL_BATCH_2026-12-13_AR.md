# تقرير دفعة تحكم Windows — اختصارات الكيبورد عبر UIA وصدق سجلات الحالة (2026-12-13)

## نطاق الدفعة (بصدق)

الأساس على `main` أخضر بعد دفعة الإصلاح السابقة (3496 ناجحًا / ruff خضر). هذه الدفعة
إضافة قدرة صغيرة حقيقية على أعلى أولوية في الأمر التنفيذي (التحكم في Windows، بند
«استخدام اختصارات الكيبورد»)، مع تصحيح سجلات حالة كانت متأخرة عن الواقع المربوط فعلًا.

### الفجوة المكتشفة بالفحص لا بالافتراض

- التحكم الفعلي بعناصر Windows عبر UIA موجود ومربوط كأدوات وكيل في
  `modules/services/agent_tools.py` (`screen_click`، `screen_type`،
  `screen_focus_control`، `screen_activate_window`، `screen_window_action`).
- لكن لا يوجد مسار لاختصارات الكيبورد (Ctrl+S، Enter، Tab...) دون مفتاح رؤية
  (GEMINI_API_KEY)؛ وكيل الكمبيوتر البصري وحده كان يغطي هذا.
- في المقابل، صفا `pywinauto` و`windows_mcp` في سجل القدرات ومركز التكاملات
  كانا يصفان الحالة بـ«قراءة فقط» — وصف متأخر عن التحكم المربوط فعلًا، وهذا
  يخالف سياسة صدق السجل نفسها.

## جدول التغيير

| البيان | المطلوب |
|---|---|
| الملف القديم | `modules/core/agents/loky_windows_native.py` (المسار الكامل كما في الجدول) |
| المصدر الجديد | داخلي: توسيع التنفيذ المملوك لـVEIO المبني على pywinauto (BSD-3) ونمط UFO (MIT) — لا نقل كود منتهَك من طرف خارجي |
| الملف الجديد | نفس الملف بعد إضافة `WindowsNativeControl.send_keys` |
| القرار | تحديث (توسيع قدرات تنفيذ قائم بدل إنشاء محرك ثانٍ) |
| سبب التفوق | نفس طبقة البوابة المركزية والتحقق والحجب الموجودة؛ لا تكرار ولا محرك موازٍ |
| التعديلات | حد 80 حرفًا، حظر Alt+F4 في كل حالاته، تركيز النافذة أولًا، بوابة `app_control` عند نقطة التنفيذ (fail-closed)، سجل تدقيق محلي، و`verification=not_checked` مع طلب إعادة فحص صريح |
| الاختبارات | `tests/test_windows_uia_control_batch.py` — عقد مصدر + سلوك fake pywinauto (تُقفل خارج Windows بالتصميم) |
| النتيجة | الأداة مربوطة؛ التشغيل الفعلي يحتاج جهاز Windows (انظر الحدود) |

| البيان | المطلوب |
|---|---|
| الملف القديم | `modules/services/agent_tools.py` |
| القرار | تحديث |
| التعديلات | أداة وكيل جديدة `screen_send_keys` بنمط الأدوات الشقيقة تمامًا: موافقة إلزامية (`risk='write'`، `always_confirm=True`)، موافقات المحافظة المحلية (`_require_screen_local`: إيقاف الطوارئ + وضع الخصوصية + `screen_local_view_enabled` + مهارة `screen_understanding`)، والبوابة المركزية داخل الطبقة |
| الاختبارات | عقد المصدر في نفس ملف الاختبارات |
| النتيجة | متاحة للوكيل عند توفر pywinauto وموافقات المحافظة |

| البيان | المطلوب |
|---|---|
| الملفات المحدَّثة للصدق | `modules/core/core_foundation/luna_capability_runtime.py` (صفا `pywinauto` و`windows_mcp`) و`modules/core/integrations/luna_integrations.py` (صف `windows_ui_inspector` في مركز التكاملات) |
| القرار | تحديث نصوص الحالة فقط — لا تغيير منطق |
| السبب | سياسة صدق السجل: الوصف يجب أن يطابق المربوط فعلًا. فاحص المحور يبقى للقراءة فقط عمدًا، والتحكم يمر عبر أدوات screen_* بموافقة صريحة |
| الاختبارات | `tests/test_capability_runtime.py` يتحقق من مفاتيح الصفوف لا نصوصها — لم يُكسر |
| النتيجة | صف `pywinauto` أصبح يذكر مسارات التنفيذ الحقيقية الثلاثة |

| البيان | المطلوب |
|---|---|
| الملفات الجديدة | `tests/test_windows_uia_control_batch.py` (7 اختبارات) و`docs/reports/VEIO_LAPTOP_WINDOWS_CONTROL_BATCH_2026-12-13_AR.md` (هذا التقرير) وتحديث `docs/research/CAPABILITY_ACTIVATION_STATUS_AR.md` |
| القرار | NEW + تحديث توثيق |
| النتيجة | خريطة القدرات تعكس الآن مسار التحكم الحقيقي |

## الأدلة والتشغيل المطلوب (بلا ادعاء)

- **لم تُشغَّل اختبارات Python في بيئة إعداد هذه الدفعة** (بيئة العمل هنا لا تنفّذ
  Python ولا تحتوي المستودع محليًا). كل التغييرات كُتبت على نمط الدفعات السابقة
  مع عقد مصدر يُنفَّذ في أي بيئة، واختبارات سلوك تُنفَّذ على Windows فقط.
- **المطلوب قبل الدمج على الجهاز:** تشغيل
  `pytest tests/test_windows_uia_control_batch.py tests/test_windows_native.py
  tests/test_integrations.py tests/test_capability_runtime.py`
  ثم اختبار يدوي حقيقي على Windows: `screen_send_keys` مع `^s` في المفكرة
  وإعادة فحص النافذة بعد الإرسال.
- GitHub Actions يظل محجوبًا بالفوترة (موثق في تقرير الدفعة السابقة) — الحل بيد مالك الحساب.

## ملفات التغيير (7)

- `modules/core/agents/loky_windows_native.py` — إضافة `send_keys`
- `modules/services/agent_tools.py` — ربط `screen_send_keys`
- `modules/core/core_foundation/luna_capability_runtime.py` — صفان للصدق
- `modules/core/integrations/luna_integrations.py` — صف الحالة
- `docs/research/CAPABILITY_ACTIVATION_STATUS_AR.md` — صفان + قسم جديد
- `tests/test_windows_uia_control_batch.py` — جديد
- `docs/reports/VEIO_LAPTOP_WINDOWS_CONTROL_BATCH_2026-12-13_AR.md` — هذا التقرير
