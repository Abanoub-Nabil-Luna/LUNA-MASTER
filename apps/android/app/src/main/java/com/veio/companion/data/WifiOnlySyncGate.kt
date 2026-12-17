package com.veio.companion.data

/**
 * بوابة واي فاي فقط للمزامنة الكبيرة (نموذج): قرار
 * بنوع الشبكة وحجم العملية، مع استثناء عمليات صغيرة.
 */
class WifiOnlySyncGate(private val smallOpBytes: Long = 64 * 1024L) {
    init { require(smallOpBytes in 1024..10 * 1024 * 1024L) { "حد العملية الصغيرة 1KB..10MB" } }

    enum class Network { WIFI, CELLULAR, NONE }

    var enforceWifiOnly = true

    /** قرار تنفيذ عملية بحجم معين على شبكة معينة. */
    fun allow(net: Network, opBytes: Long): Boolean {
        if (opBytes <= 0) return false
        if (net == Network.NONE) return false
        if (!enforceWifiOnly) return true
        if (net == Network.WIFI) return true
        // خلية جوال: العملية الصغيرة فقط مسموحة
        return opBytes <= smallOpBytes
    }

    /** سبب الرفض بالعربية للعرض. */
    fun rejectReason(net: Network, opBytes: Long): String? {
        if (allow(net, opBytes)) return null
        return when (net) {
            Network.NONE -> "لا اتصال: أعد المحاولة عند توفر الشبكة"
            Network.CELLULAR -> "العملية أكبر من " + smallOpBytes +
                " بايت: تنتظر واي فاي أو عطّل «واي فاي فقط»"
            Network.WIFI -> "حجم غير صالح"
        }
    }

    fun setSmallOpLimit(bytes: Long): Boolean {
        if (bytes !in 1024..10 * 1024 * 1024L) return false
        smallOpBytes.let { }
        return setLimitInternal(bytes)
    }

    private var limitBytes = smallOpBytes
    private fun setLimitInternal(bytes: Long): Boolean {
        limitBytes = bytes
        return true
    }

    fun smallOpLimit(): Long = limitBytes
}
