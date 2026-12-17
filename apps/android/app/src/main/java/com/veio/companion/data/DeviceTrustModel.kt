package com.veio.companion.data

/**
 * ثقة الأجهزة (نموذج): جهاز موثوق بعد إقران، بصمة مفتاح،
 * تقييد جهاز واحد نشط، وسجل إبطال.
 */
class DeviceTrustModel {
    data class Device(val id: String, val fingerprint: String, val pairedTs: Long) {
        var trusted: Boolean = true
    }

    private val devices = linkedMapOf<String, Device>()
    var activeDeviceId: String? = null
        private set

    /** تسجيل جهاز موثوق جديد — بصمة 64 خانة سداسية فقط. */
    fun register(id: String, fingerprint: String, ts: Long): Boolean {
        if (id.isBlank() || fingerprint.length != 64) return false
        val fp = fingerprint.lowercase()
        if (fp.any { !(it in '0'..'9' || it in 'a'..'f') }) return false
        if (devices.containsKey(id)) return false
        if (devices.values.any { it.fingerprint == fp }) return false
        devices[id] = Device(id, fp, ts)
        if (activeDeviceId == null) activeDeviceId = id
        return true
    }

    fun find(id: String): Device? = devices[id]

    fun isTrusted(id: String): Boolean = devices[id]?.trusted == true

    fun isActive(id: String): Boolean = activeDeviceId == id && isTrusted(id)

    /** تبديل الجهاز النشط لجهاز موثوق آخر. */
    fun switchActive(id: String): Boolean {
        if (!isTrusted(id)) return false
        activeDeviceId = id
        return true
    }

    /** إبطال جهاز؛ إن كان نشطًا ينتقل النشط لأول موثوق. */
    fun revoke(id: String): Boolean {
        val d = devices[id] ?: return false
        d.trusted = false
        if (activeDeviceId == id) {
            activeDeviceId = devices.values.firstOrNull { it.trusted }?.id
        }
        return true
    }

    fun trustedCount(): Int = devices.values.count { it.trusted }
}
