package com.veio.companion.data

/**
 * سياسة نوع الشبكة: تقرر ماذا يُرسل الآن بحسب الشبكة (واي فاي/بيانات/
 * مفقودة) والشاحن. القرارات مغلقة بالأسباب العربية.
 */
class NetworkTypePolicy {

    enum class Network { WIFI, METERED, NONE }

    data class Decision(val go: Boolean, val reason: String, val maxChunkBytes: Long)

    companion object {
        const val WIFI_CHUNK = 4L * 1024 * 1024      // 4MB لكل طلب
        const val METERED_CHUNK = 512L * 1024        // 512KB فقط
    }

    /** قرار رفع دفعة مرفقات. */
    fun uploadsDecision(
        network: Network,
        chargerPlugged: Boolean,
        batteryPercent: Int,
        pendingBytes: Long
    ): Decision = when (network) {
        Network.NONE -> Decision(false, "لا اتصال شبكة", 0)
        Network.WIFI -> Decision(true, "واي فاي — رفع كامل", WIFI_CHUNK)
        Network.METERED -> when {
            chargerPlugged -> Decision(true, "بيانات الجوال مع الشاحن — رفع مصغر", METERED_CHUNK)
            batteryPercent <= 25 -> Decision(false, "بيانات الجوال وبطارية منخفضة — انتظر", 0)
            pendingBytes > 2L * 1024 * 1024 -> Decision(
                false,
                "الدفعة كبيرة (" + (pendingBytes / (1024L * 1024)) + " ميجابايت) — انتظر واي فاي",
                0
            )
            else -> Decision(true, "بيانات الجوال — رفع مصغر", METERED_CHUNK)
        }
    }

    /** قرار سحب إشعارات: خفيف — يسمح على أي شبكة موجودة. */
    fun notificationsDecision(network: Network): Decision = when (network) {
        Network.NONE -> Decision(false, "لا اتصال شبكة", 0)
        else -> Decision(true, "الإشعارات خفيفة على أي شبكة", 64L * 1024)
    }

    /** قرار مزامنة رسائل الشات: متوسط. */
    fun messagesDecision(network: Network, batteryPercent: Int): Decision = when {
        network == Network.NONE -> Decision(false, "لا اتصال شبكة", 0)
        network == Network.METERED && batteryPercent <= 10 ->
            Decision(false, "بطارية حرجة على بيانات الجوال — انتظر", 0)
        network == Network.METERED -> Decision(true, "بيانات الجوال — مزامنة مصغرة", METERED_CHUNK)
        else -> Decision(true, "واي فاي — مزامنة كاملة", WIFI_CHUNK)
    }
}
