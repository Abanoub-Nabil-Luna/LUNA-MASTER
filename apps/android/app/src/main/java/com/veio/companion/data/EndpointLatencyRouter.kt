package com.veio.companion.data

/**
 * موجّه زمن الاستجابة: يختار "جرعة الطلب" بحسب جودة الاتصال الحالية
 * (من ConnectionLatencyMeter): جيد = دفعة كاملة، بطيء = مصغرة، رديء =
 * نبضة فقط. الهدف تقليل المحاولات المهدرة على شبكة سيئة.
 */
class EndpointLatencyRouter {

    enum class Quality { GOOD, FAIR, POOR, UNKNOWN }

    enum class Dose { FULL, SMALL, PULSE_ONLY, NONE }

    data class Dose(val dose: Dose, val reason: String, val maxItemsPerRequest: Int)

    fun route(quality: Quality, queuedItems: Int): Dose = when (quality) {
        Quality.UNKNOWN ->
            if (queuedItems > 0) Dose(Dose.SMALL, "جودة غير معروفة — دفعة صغيرة تجريبية", 1)
            else Dose(Dose.PULSE_ONLY, "لا طابور — نبضة فقط", 0)
        Quality.GOOD -> Dose(Dose.FULL, "جودة جيدة — دفعة كاملة", 8)
        Quality.FAIR -> Dose(Dose.SMALL, "جودة مقبولة — دفعة مصغرة", 2)
        Quality.POOR -> Dose(Dose.PULSE_ONLY, "جودة رديئة — نبضة وحالة فقط", 0)
    }

    /** تحويل متوسط مللي ثانية إلى جودة (متوافق مع عتبات المقياس). */
    fun qualityFromAvg(avgMs: Long?): Quality = when {
        avgMs == null -> Quality.UNKNOWN
        avgMs <= 150 -> Quality.GOOD
        avgMs <= 500 -> Quality.FAIR
        else -> Quality.POOR
    }

    /** هل يستحق الانتظار بدل الإرسال؟ (رديء وطابور صغير) */
    fun shouldDefer(quality: Quality, queuedItems: Int): Boolean =
        quality == Quality.POOR && queuedItems < 5
}
