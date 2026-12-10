# تقرير تنفيذ LOKY-066/068/069 — تحكم النوافذ والجلسات (10 ديسمبر 2026)

ثالث أصعب بنود المستوى A من [سجل اعتماد المصادر المفتوحة](../research/TIER_A_OPEN_SOURCE_ADOPTION_2026-12-10_AR.md) (PR #133).

## النطاق

- محرك مستقل: `modules/core/loky_window_control.py` — **بلا أي تعديل على `main.py`**.
- اختبارات: `tests/test_loky_window_control.py` — 19 اختبارًا بلا pywinauto ولا نوافذ حقيقية (backend محقون بالكامل).
- اعتمادية اختيارية موثقة في `requirements-optional.txt`: pywinauto (BSD-3-Clause).

## ما منفذ فعلًا

- LOKY-069 التحكم المكاني: عد النوافذ، تركيز بالعنوان (رفض الغموض بقائمة مرشحين — لا تخمين صامت)، نقل/تحجيم مع تقييد داخل الشاشة (حد أدنى للحجم، وإبقاء النافذة مرئية).
- LOKY-066 التفاعل مع العناصر: قراءة عناصر النافذة (control_type + title) عبر pywinauto UIA — قراءة فقط.
- LOKY-068 الجلسات: تسجيل أحداث JSON بمخطط مُصدَر، رفض أنماط الأسرار قبل التخزين (passwords/API keys/GitHub tokens)، مراجعة، وإعادة تشغيل بـ `dry_run` افتراضي و`confirm=True` صريح للتنفيذ.
- حالات صادقة: `unavailable_needs_setup` / `error_window_not_found` / `error_ambiguous_title` / `error_backend_failed` / `error_confirmation_required` / `error_callback…` — لا ادعاء تحكم بلا أدوات.

## الأمان

- النطاق مقيد عمدًا: عد + تركيز + نقل/تحجيم + قراءة عناصر. **لا حقن مدخلات لوحة مفاتيح ولا عمليات نظام** — التوسع قرار مالك موثق.
- الإعادة: خطة قابلة للمراجعة قبل التنفيذ، خطوات مجهولة/مشبوهة تُتخطى بأمانة.
- backend حقيقي رقيق فوق pywinauto Desktop(backend="uia") — تحميل مؤجل.

## ما ليس منفذًا (حدود صادقة)

- **لم تُشغَّل الاختبارات بعد**: `python -m pytest tests/test_loky_window_control.py -v`
- لا ربط بعد بحلقة الوكيل أو بوابة الأمان في `main.py` (خطوة تالية بموافقة المالك).
- المصفوفة سترتقي للثلاث سجلات إلى `partial` بعد الدمج؛ الأعلى بعد تشغيل حقيقي على Windows.

## ملاحظة دمج

- تعارض محتمل بسيط مع PR #135 و #136 على `requirements-optional.txt` — الحل: الإبقاء على كل الأقسام.