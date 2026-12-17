package com.veio.companion.data

/**
 * مدقّق حمولة الإشعارات القادمة من الخادم: يفحص الشكل قبل العرض —
 * مصدر معروف، عنوان/نص بحدود، زمن معقول، حقل مجهول مقبول (تفسير
 * متسامح للإضافات المستقبلية) لكن الحقول الحرجة ناقصة → رفض.
 */
class PushPayloadValidator(
    private val maxTitleChars: Int = 60,
    private val maxBodyChars: Int = 140,
    private val maxFutureSkewMs: Long = 60_000,
    private val maxAgeMs: Long = 24L * 60 * 60 * 1000
) {
    data class Payload(
        val source: String,
        val title: String,
        val body: String,
        val receivedAtMs: Long
    )

    data class Verdict(val valid: Boolean, val reason: String, val cleaned: Payload?)

    private val knownSources = setOf("whatsapp", "telegram", "sms", "gmail", "calendar", "system")

    fun validate(p: Payload, nowMs: Long): Verdict = when {
        p.source.isBlank() -> Verdict(false, "المصدر فارغ", null)
        p.source !in knownSources -> Verdict(false, "مصدر غير معروف: مصادر مغلقة فقط", null)
        p.title.isBlank() && p.body.isBlank() -> Verdict(false, "عنوان ونص فارغان معًا", null)
        p.title.length > maxTitleChars * 2 -> Verdict(false, "عنوان متطاول بغير المعقول", null)
        p.body.length > maxBodyChars * 4 -> Verdict(false, "نص متطاول بغير المعقول", null)
        p.receivedAtMs > nowMs + maxFutureSkewMs -> Verdict(false, "زمن مستقبلي غير معقول", null)
        p.receivedAtMs < nowMs - maxAgeMs -> Verdict(false, "إشعار أقدم من يوم — تجاوز", null)
        else -> Verdict(true, "سليم", Payload(
            source = p.source,
            title = p.title.take(maxTitleChars),
            body = p.body.take(maxBodyChars).replace('\n', ' ').trim(),
            receivedAtMs = p.receivedAtMs
        ))
    }

    /** يفلتر دفعة: السليم فقط، مع عدّ المرفوض. */
    fun filterBatch(items: List<Payload>, nowMs: Long): Pair<List<Payload>, Int> {
        val ok = mutableListOf<Payload>()
        var rejected = 0
        for (p in items) {
            val v = validate(p, nowMs)
            if (v.valid) ok.add(v.cleaned!!) else rejected++
        }
        return ok to rejected
    }
}
