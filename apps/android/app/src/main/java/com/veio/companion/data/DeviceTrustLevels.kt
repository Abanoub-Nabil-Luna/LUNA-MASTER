package com.veio.companion.data

/**
 * مستويات ثقة جهاز الرفيق: جديد/موثوق/مُعيد الإقران، مع
 * ترقية بعد إقران ناجح وتراجع عند فشل متكرر. القرار مغلقة.
 */
class DeviceTrustLevels(
    private val maxFailures: Int = 3
) {
    enum class Level { NEW, REPAIRED, TRUSTED, BLOCKED }

    data class Device(val id: String, var level: Level = Level.NEW, var failures: Int = 0, var successes: Int = 0)

    private val devices = HashMap<String, Device>()

    fun levelOf(id: String): Level? = devices[id]?.level

    fun register(id: String): Boolean {
        if (id.isBlank()) return false
        devices.getOrPut(id) { Device(id) }
        return true
    }

    fun onSuccess(id: String): Boolean {
        val d = devices[id] ?: return false
        d.failures = 0
        d.successes++
        d.level = when {
            d.level == Level.BLOCKED -> Level.REPAIRED // مسموح إعادة الثقة بعد نجاح
            d.successes >= 3 -> Level.TRUSTED
            else -> Level.REPAIRED
        }
        return true
    }

    fun onFailure(id: String): Boolean {
        val d = devices[id] ?: return false
        d.failures++
        d.successes = 0
        if (d.failures >= maxFailures) {
            d.level = Level.BLOCKED
            return true // حُجب الآن
        }
        return false
    }

    fun isBlocked(id: String): Boolean = devices[id]?.level == Level.BLOCKED

    /** هل يمكن لهذا المستوى رفع مرفقات؟ الحجب فقط يمنع. */
    fun canUpload(id: String): Boolean {
        val lvl = devices[id]?.level ?: return false
        return lvl != Level.BLOCKED
    }
}
