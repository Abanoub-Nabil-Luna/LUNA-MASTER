package com.veio.companion.data

/**
 * جدول نسخ احتياطي للرفيق: مرة يوميًا في نافذة مسموحة،
 * فقط على الشاحن أو واي فاي بحسب الإعداد، وبعد آخر نسخة
 * فاصل أدنى. قرار مغلق — التنفيذ الفعلي على الجهاز لاحقًا.
 */
class BackupScheduleModel(
    private val minIntervalMs: Long = 20 * 60 * 60_000 // ~20 ساعة
) {
    var requireCharging: Boolean = false
        private set
    var requireWifi: Boolean = true
        private set
    var windowStartMin: Int = 2 * 60
        private set
    private var lastBackupMs = 0L

    fun configure(charging: Boolean, wifi: Boolean, windowStart: Int): Boolean {
        if (windowStart !in 0..1439) return false
        requireCharging = charging
        requireWifi = wifi
        windowStartMin = windowStart
        return true
    }

    fun recordBackup(atMs: Long) {
        if (atMs > lastBackupMs) lastBackupMs = atMs
    }

    fun lastBackup(): Long = lastBackupMs

    /** هل حان وقت نسخة الآن (كل الشروط)؟ */
    fun dueNow(nowMs: Long, charging: Boolean, wifi: Boolean, minuteOfDay: Int): Boolean {
        if (requireCharging && !charging) return false
        if (requireWifi && !wifi) return false
        if (minuteOfDay !in windowStartMin..(windowStartMin + 59).coerceAtMost(1439)) return false
        if (lastBackupMs != 0L && nowMs - lastBackupMs < minIntervalMs) return false
        return true
    }

    fun nextEligibleAfter(nowMs: Long): Long =
        if (lastBackupMs == 0L) nowMs else lastBackupMs + minIntervalMs
}
