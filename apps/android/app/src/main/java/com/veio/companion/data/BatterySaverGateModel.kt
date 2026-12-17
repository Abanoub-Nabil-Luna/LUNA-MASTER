package com.veio.companion.data

/**
 * بوابة المزامنة الواعية بالبطارية: تمنع المزامنة الخلفية الثقيلة
 * عند بطارية منخفضة أو أثناء موفّر الطاقة، وتسمح عند الشحن.
 * النظام #21: مزامنة خلفية محدودة بالبطارية — القرار مغلق.
 */
class BatterySaverGateModel(
    private val lowThresholdPercent: Int = 15,
    private val mediumThresholdPercent: Int = 30
) {
    enum class PowerState { CHARGING, NORMAL, POWER_SAVER }

    init {
        require(lowThresholdPercent in 1..99 && mediumThresholdPercent in lowThresholdPercent..99) {
            "عتبات غير منطقية"
        }
    }

    /** قرار المزامنة: مستوى البطارية وحالة الطاقة تُمرران من الخارج. */
    fun allowSync(percent: Int, state: PowerState, userRequested: Boolean): Decision {
        require(percent in 0..100) { "نسبة بطارية خارج النطاق" }
        return when {
            state == PowerState.CHARGING -> Decision.ALLOW
            state == PowerState.POWER_SAVER && !userRequested -> Decision.BLOCK
            percent <= lowThresholdPercent && !userRequested -> Decision.BLOCK
            percent <= mediumThresholdPercent && !userRequested -> Decision.DEFER
            else -> Decision.ALLOW
        }
    }

    /** هل يُسمح برفع مرفق ثقيل الآن؟ (أصرم من مزامنة النصوص) */
    fun allowHeavyUpload(percent: Int, state: PowerState): Boolean =
        allowSync(percent, state, userRequested = false) == Decision.ALLOW

    /** نص التفسير المعروض للمستخدم. */
    fun explain(d: Decision): String = when (d) {
        Decision.ALLOW -> "المزامنة مسموحة الآن"
        Decision.DEFER -> "تُؤجَّل المزامنة حتى ارتفاع البطارية أو الشحن"
        Decision.BLOCK -> "أُوقفت المزامنة الخلفية لتوفير البطارية"
    }

    enum class Decision { ALLOW, DEFER, BLOCK }
}
