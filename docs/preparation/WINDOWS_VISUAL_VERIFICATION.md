# WINDOWS_VISUAL_VERIFICATION — التحقق البصري على Windows

> الحالة: **BLOCKED** — لا بيئة Windows ولا قدرة لقطات شاشة في بيئة التنفيذ الحالية (Linux headless بلا libglib، لا QCoreApplication ولا عرض).

## 1. ما هو محجوب بالضبط

| البند | الحالة المطلوبة | الحالة الفعلية |
|---|---|---|
| Frost light (الشاشة الرئيسية/الصفحات) | WINDOWS VERIFIED بلقطة | BLOCKED |
| Frost dark | WINDOWS VERIFIED بلقطة | BLOCKED |
| الثيم الداكن الافتراضي القائم | WINDOWS VERIFIED بلقطة | BLOCKED |
| RTL وLTR (كل الصفحات) | WINDOWS VERIFIED بلقطتين | BLOCKED |
| تحجيم النص (font scale) وإعادة تحجيم النافذة | WINDOWS VERIFIED | BLOCKED |
| Frosted Glass (تشغيل/إيقاف `LUNA_GLASS`) | WINDOWS VERIFIED | BLOCKED |
| smoke test إطلاق التطبيق من الحزمة | ينفَّذ في CI فقط | ينتظر تشغيل السير المصحح |

## 2. ما فُعل بدلًا من الادعاء

- فحوص مصدر ولوجيك واسعة (1037 اختبارًا ناجحًا) تشمل حمايات تخطيط/ثيم/اتجاه على مستوى الكود (`test_frost_home.py`, `test_identity.py`, `test_layout_contract.py`, `test_pages_contract.py`).
- **لا يُدّعى تطابق بصري من اختبارات المصدر** — هذا النوع من الإثبات غير مقبول وفق قواعد المهمة.

## 3. ما يلزم لإلغاء الحجب

1. تشغيل التطبيق على Windows 10 و11 (أو آلة افتراضية/مستخدم حقيقي).
2. لقطات لكل بند أعلاه + مقارنة بالمرجع البصري (AYO Frost / Ice Glass).
3. تسجيل النتائج في هذا الملف مع روابط اللقطات، ثم ترقية الحالة إلى WINDOWS VERIFIED.

## 4. إصلاح صحة نصي منجز ضمن هذه المرحلة

- نص «LUNA Pro — فيكس مجاني كامل — بلا حدود» (ادعاء حساب/اشتراك/استخدام غير محدود غير مدعوم) استُبدل في بطاقة القائمة الجانبية وصف Quick Overview بنص صادق مشتق من الحالة المدعومة: **«الخطة — محلية بالكامل — بلا اشتراك»**، مع حماية مصدر جديدة `test_no_false_entitlement_claims` تمنع رجوع الادعاء.
