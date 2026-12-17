package com.veio.companion.data

/**
 * عدّاد استهلاك بيانات مقنّنة: بايتات مرفوعة/منزلة هذا الشهر،
 * تنبيه عتبة، وسقف شهري يوقف الرفع الخلوي. أرقام مُمررة فقط.
 */
class MeteredPolicyModel(private val monthlyCapBytes: Long = 2L * 1024 * 1024 * 1024) {
    init {
        require(monthlyCapBytes > 0) { "سقف غير صالح" }
    }

    private var monthKey = ""
    private var uploaded = 0L
    private var downloaded = 0L
    private var warnPercent = 80

    fun setWarnPercent(p: Int): Boolean {
        if (p !in 10..99) return false
        warnPercent = p
        return true
    }

    private fun roll(key: String) {
        if (key != monthKey) {
            monthKey = key
            uploaded = 0
            downloaded = 0
        }
    }

    fun recordUpload(key: String, bytes: Long): Boolean {
        if (bytes < 0) return false
        roll(key)
        uploaded += bytes
        return true
    }

    fun recordDownload(key: String, bytes: Long): Boolean {
        if (bytes < 0) return false
        roll(key)
        downloaded += bytes
        return true
    }

    fun usedBytes(): Long = uploaded + downloaded

    fun usedPercent(): Int = ((usedBytes() * 100) / monthlyCapBytes).toInt().coerceAtMost(100)

    /** حالة: ok / warn / capped. */
    fun status(): String = when {
        usedBytes() >= monthlyCapBytes -> "capped"
        usedPercent() >= warnPercent -> "warn"
        else -> "ok"
    }

    fun canUploadCellular(): Boolean = usedBytes() < monthlyCapBytes

    fun remainingBytes(): Long = (monthlyCapBytes - usedBytes()).coerceAtLeast(0)

    fun resetMonth(key: String) { roll(key) }
}
