package com.veio.companion.data

/**
 * واجهة تأجيل رسالة: خيارات محصورة (15 دقيقة/ساعة/غدًا 9)
 * وتحسب الموعد النهائي بالوقت الممرر — لا مؤقتات حقيقية.
 * النظام #21: تأجيل قراءة رسالة لاحقًا.
 */
class MessageSnoozeUiModel {
    enum class Preset(val minutes: Long?) {
        SOON_15(15L), ONE_HOUR(60L), TOMORROW_9(null)
    }

    /** الموعد النهائي بالمللي ثانية لخيار، من الآن الممرر. */
    fun dueAtMillis(preset: Preset, nowMillis: Long): Long {
        require(nowMillis >= 0) { "زمن سالب" }
        return when (preset) {
            Preset.SOON_15 -> nowMillis + 15 * 60_000L
            Preset.ONE_HOUR -> nowMillis + 60 * 60_000L
            Preset.TOMORROW_9 -> startOfNextDay(nowMillis) + 9 * 60 * 60_000L
        }
    }

    /** بداية اليوم التالي (تقدير محلي 24 ساعة من بداية اليوم). */
    private fun startOfNextDay(nowMillis: Long): Long {
        val dayMs = 24 * 60 * 60_000L
        val todayStart = nowMillis - (nowMillis % dayMs)
        return todayStart + dayMs
    }

    /** نصوص الأزرار الثلاثة. */
    fun labels(): List<String> = listOf("15 دقيقة", "ساعة", "غدًا 9 صباحًا")

    /** النص بعد التأجيل الناجح. */
    fun confirmation(label: String): String = "أُجّلت حتى " + label

    /** هل يظهر خيار الغد فقط مساءً؟ (قرار عرض تكميلي) */
    fun showTomorrowOption(nowMillis: Long): Boolean {
        val dayMs = 24 * 60 * 60_000L
        val hourOfDay = (nowMillis % dayMs) / (60 * 60_000L)
        return hourOfDay >= 18
    }
}
