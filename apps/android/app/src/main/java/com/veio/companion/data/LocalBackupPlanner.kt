package com.veio.companion.data

/**
 * مخطط نسخ احتياطي محلي (نموذج): جدولة نسخ بفاصل أيام،
 * شرط شحن/واي فاي اختياري، حد عدد النسخ المحفوظة، وحذف
 * الأقدم عند التجاوز. قرارات فقط — بلا قرص.
 */
class LocalBackupPlanner(private val keepCount: Int = 3) {
    init { require(keepCount in 1..20) { "عدد النسخ 1..20" } }

    data class Backup(val id: String, val ts: Long, val bytes: Long)

    private var intervalDays = 7
    private var requireCharging = false
    private val backups = mutableListOf<Backup>()

    fun configure(intervalDaysNew: Int, requireChargingNew: Boolean): Boolean {
        if (intervalDaysNew !in 1..30) return false
        intervalDays = intervalDaysNew
        requireCharging = requireChargingNew
        return true
    }

    fun intervalDaysValue(): Int = intervalDays

    /** هل حان وقت نسخة جديدة؟ */
    fun due(lastBackupTs: Long, nowTs: Long, charging: Boolean): Boolean {
        if (requireCharging && !charging) return false
        return nowTs - lastBackupTs >= intervalDays * 86_400_000L
    }

    /** تسجيل نسخة مكتملة مع تقليم الأقدم. */
    fun record(id: String, ts: Long, bytes: Long): Boolean {
        if (id.isBlank() || backups.any { it.id == id }) return false
        if (bytes <= 0) return false
        backups.add(Backup(id, ts, bytes))
        while (backups.size > keepCount) {
            backups.removeAt(backups.indexOf(backups.minByOrNull { it.ts }!!))
        }
        return true
    }

    fun list(): List<Backup> = backups.sortedByDescending { it.ts }.toList()

    fun totalBytes(): Long = backups.sumOf { it.bytes }

    fun count(): Int = backups.size
}
