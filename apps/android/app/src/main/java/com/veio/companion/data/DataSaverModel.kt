package com.veio.companion.data

/**
 * وضع توفير بيانات (نموذج): تفعيل يدوي/تلقائي بحسب
 * الشبكة، تقليص جودة المعاينات، وتأجيل التنزيلات الكبيرة.
 */
class DataSaverModel {
    enum class Trigger { MANUAL, ON_CELLULAR, NEVER }

    var trigger: Trigger = Trigger.NEVER

    private var manualOn = false

    fun setManual(on: Boolean) { manualOn = on }

    /** هل الوضع فعال الآن؟ */
    fun active(net: WifiOnlySyncGate.Network): Boolean = when (trigger) {
        Trigger.MANUAL -> manualOn
        Trigger.ON_CELLULAR -> net == WifiOnlySyncGate.Network.CELLULAR
        Trigger.NEVER -> false
    }

    /** جودة معاينة مصغرات: 0 عادية، 1 منخفضة، 2 أدنى. */
    fun thumbnailQuality(net: WifiOnlySyncGate.Network): Int =
        if (active(net)) 2 else 0

    /** تأجيل تنزيل مرفق كبير؟ */
    fun deferDownload(net: WifiOnlySyncGate.Network, bytes: Long): Boolean {
        if (!active(net)) return false
        return bytes > 1024 * 1024 // أكبر من 1MB يؤجل
    }

    /** نص عربي للحالة. */
    fun statusText(net: WifiOnlySyncGate.Network): String =
        if (active(net)) "توفير البيانات: مفعل" else "توفير البيانات: متوقف"
}
