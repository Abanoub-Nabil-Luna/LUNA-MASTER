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

    enum class Level { TRUSTED, NOTICE, WARN }

    data class Inputs(
        val pairedAtMs: Long,
        val consecutiveSignatureFailures: Int,
        val serverAddressChanged: Boolean,
        val nowMs: Long
    ) {
        init {
            require(pairedAtMs >= 0L) { "وقت الإقران لا يكون سالبًا" }
            require(consecutiveSignatureFailures >= 0) { "عدد إخفاقات التوقيع لا يكون سالبًا" }
            require(nowMs >= 0L) { "وقت التقييم لا يكون سالبًا" }
        }
    }

    data class Evaluation(
        val level: Level,
        val reasons: List<String>
    )

    /** Evaluate trust age, signature failures, and server identity changes. */
    fun evaluate(input: Inputs): Evaluation {
        val reasons = mutableListOf<String>()
        if (input.pairedAtMs > input.nowMs) {
            reasons += "تاريخ إقران الجهاز غير صالح؛ أعد التحقق من هوية الجهاز."
        } else if (input.nowMs - input.pairedAtMs >= STALE_PAIRING_AFTER_MS) {
            reasons += "مرّ على إقران الجهاز 90 يومًا أو أكثر؛ يُنصح بإعادة التحقق."
        }

        if (input.serverAddressChanged) {
            reasons += "تغيّر عنوان الخادم منذ آخر إقران؛ راجع هوية الخادم قبل المتابعة."
        }

        if (input.consecutiveSignatureFailures >= SIGNATURE_FAILURE_WARN_THRESHOLD) {
            reasons += "فشل التحقق من التوقيع ${input.consecutiveSignatureFailures} مرات متتالية؛ أوقف المزامنة وراجع الجهاز."
        }

        val level = when {
            input.consecutiveSignatureFailures >= SIGNATURE_FAILURE_WARN_THRESHOLD -> Level.WARN
            reasons.isNotEmpty() -> Level.NOTICE
            else -> Level.TRUSTED
        }
        return Evaluation(level, reasons.toList())
    }

    /** High-risk signature failures require an explicit decision. */
    fun needsDialog(evaluation: Evaluation): Boolean =
        evaluation.level == Level.WARN

    /** Concise Arabic status text for the trusted-device interface. */
    fun line(evaluation: Evaluation): String = when (evaluation.level) {
        Level.TRUSTED -> "الثقة سليمة"
        Level.NOTICE -> "ملاحظات: " + evaluation.reasons.joinToString("؛ ")
        Level.WARN -> "تحذير: " + evaluation.reasons.joinToString("؛ ")
    }

    companion object {
        const val STALE_PAIRING_AFTER_MS = 90L * 24 * 60 * 60 * 1000
        const val SIGNATURE_FAILURE_WARN_THRESHOLD = 3
    }
}
