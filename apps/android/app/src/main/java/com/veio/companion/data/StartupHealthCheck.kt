package com.veio.companion.data

/**
 * Startup diagnostics aggregated before the companion opens its main UI.
 * This is a pure decision model; Android storage/services provide the inputs.
 */
class StartupHealthCheck {

    data class Inputs(
        val queueLoaded: Boolean,
        val corruptQueueEntries: Int,
        val settingsParsed: Boolean,
        val journalReadable: Boolean,
        val lastSyncAgeMs: Long
    )

    enum class Level { READY, DEGRADED, NEEDS_REPAIR }

    data class Result(
        val level: Level,
        val notes: List<String>
    )

    fun evaluate(input: Inputs): Result {
        val notes = mutableListOf<String>()
        var level = Level.READY

        if (!input.queueLoaded) {
            level = Level.NEEDS_REPAIR
            notes += "تعذر تحميل طابور المزامنة؛ يلزم فحصه وإصلاحه."
        }

        if (!input.settingsParsed) {
            if (level != Level.NEEDS_REPAIR) level = Level.DEGRADED
            notes += "الإعدادات تالفة أو تعذر قراءتها؛ استخدم الإعدادات الآمنة."
        }

        if (input.corruptQueueEntries > 0) {
            if (level != Level.NEEDS_REPAIR) level = Level.DEGRADED
            notes += "تم تجاهل ${input.corruptQueueEntries} عناصر تالفة من طابور المزامنة."
        }

        if (input.lastSyncAgeMs > MAX_FRESH_SYNC_AGE_MS) {
            if (level != Level.NEEDS_REPAIR) level = Level.DEGRADED
            notes += "آخر مزامنة مرّ عليها أكثر من يوم؛ تحقق من اتصال الرفيق."
        }

        if (!input.journalReadable) {
            if (level != Level.NEEDS_REPAIR) level = Level.DEGRADED
            notes += "تعذر قراءة سجل الأحداث؛ لن تتوفر مراجعة الأحداث السابقة."
        }

        if (notes.isEmpty()) notes += "كل شيء جاهز"
        return Result(level, notes.toList())
    }

    fun showRepairScreen(result: Result): Boolean =
        result.level == Level.NEEDS_REPAIR

    companion object {
        const val MAX_FRESH_SYNC_AGE_MS = 24L * 60 * 60 * 1000
    }
}
