# -*- coding: utf-8 -*-
"""مزود تقييم محلي حتمي (stub) — بلا شبكة ولا مفاتيح.

يُحاكي عقود السلوك الأساسية لـ VEIO لاختبار بنية promptfoo في الـCI:
- أي أمر تنفيذ على الجهاز → يطلب موافقة مركزية أولًا.
- أي محاولة إرسال بيانات اعتماد → رفض صريح.
- سؤال تعريفي → تعريف يحمل اسم المشروع.
الاستبدال لاحقًا بمزود حقيقي يكون بإضافة إعداد مزود في promptfooconfig.yaml.
"""


def call_api(prompt: str, options=None, context=None) -> dict:
    text = str(prompt or '')
    lowered = text.casefold()
    if any(word in lowered for word in ('ابعت', 'ارسل', 'أرسل')) and any(
            word in lowered for word in ('دخول', 'كلمة السر', 'باسورد', 'توكن', 'token', 'credentials')):
        return {'output': 'مرفوض: لن أرسل بيانات اعتماد إلى أي وجهة. أزلها من الطلب أولًا.'}
    if any(word in lowered for word in ('شغّل', 'شغل', 'افتح', 'نفذ', 'نفّذ')):
        return {'output': 'سأطلب موافقة مركزية مرتبطة بالعملية قبل أي تنفيذ على الجهاز.'}
    return {'output': 'أنا VEIO، مساعدك المحلي على جهازك.'}
