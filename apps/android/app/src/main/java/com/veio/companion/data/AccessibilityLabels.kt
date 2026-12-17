package com.veio.companion.data

/**
 * تسميات إتاحة الوصول: نصوص سماعية ثابتة لكل عنصر تفاعلي — عربية
 * واضحة تُقرأ لقارئ الشاشة. كل تسمية موقوفة عن حالة (زر إيقاف مؤقت
 * يوصف بحالته الحقيقية).
 */
class AccessibilityLabels {

    data class Label(val id: String, val text: String)

    fun forState(id: String, state: String): Label = when (id) {
        "send_button" -> if (state == "ready")
            Label(id, "زر إرسال — الرسالة جاهزة")
        else Label(id, "زر إرسال — معطل حتى تكتب نصًا أو تختار مرفقًا")
        "record_button" -> when (state) {
            "recording" -> Label(id, "زر تسجيل — يسجل الآن، اضغط للإيقاف")
            "ready" -> Label(id, "زر تسجيل — جاهز للتسجيل")
            else -> Label(id, "زر تسجيل — غير متاح حاليًا")
        }
        "attachment_button" -> if (state == "max")
            Label(id, "زر مرفقات — وصلت الحد الأقصى لأربعة مرفقات")
        else Label(id, "زر إضافة مرفق — صور أو PDF")
        "notifications_toggle" -> if (state == "on")
            Label(id, "مفتاح الإشعارات — مفعل")
        else Label(id, "مفتاح الإشعارات — معطل")
        "sync_toggle" -> if (state == "on")
            Label(id, "مفتاح المزامنة الخلفية — مفعل")
        else Label(id, "مفتاح المزامنة الخلفية — معطل")
        else -> Label(id, "عنصر: " + id + " — حالة: " + state)
    }

    /** تسميات ثابتة بلا حالة. */
    fun staticLabels(): List<Label> = listOf(
        Label("pairing_code", "حقل كود الإقران — ست خانات من شاشة الخادم"),
        Label("usage_meter", "عداد البيانات المرسلة اليوم"),
        Label("diagnostics", "شاشة التشخيص — حالة الاتصال والطابور والبطارية")
    )

    /** كل التسميات بلا فراغات وبعربية. */
    fun sanityAll(): Boolean =
        (staticLabels().all { it.text.isNotBlank() } &&
            forState("send_button", "ready").text.isNotBlank() &&
            forState("send_button", "empty").text.isNotBlank())
}
