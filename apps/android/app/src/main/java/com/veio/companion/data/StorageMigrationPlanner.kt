package com.veio.companion.data

/**
 * مخطط ترحيل تخزين الرفيق: خطوات مُرقّمة من إصدار إلى إصدار،
 * تنفيذها تسلسلي بلا تخطي، مع سجل ما نُفّذ لاستئناف آمن.
 * لا I/O هنا — فقط الخطة والقرار؛ التنفيذ الفعلي في طبقة التخزين.
 */
class StorageMigrationPlanner(
    private val steps: List<Step> = emptyList()
) {
    data class Step(val from: Int, val to: Int, val description: String)

    private val ordered = steps.sortedBy { it.from }

    /** المسار الكامل من الإصدار الحالي إلى الهدف. */
    fun plan(currentVersion: Int, targetVersion: Int): List<Step> {
        if (currentVersion < 0 || targetVersion < 0) return emptyList()
        if (currentVersion >= targetVersion) return emptyList()
        val path = mutableListOf<Step>()
        var v = currentVersion
        while (v < targetVersion) {
            val next = ordered.firstOrNull { it.from == v } ?: return emptyList()
            path.add(next)
            v = next.to
        }
        return path
    }

    /** هل الخطة قابلة للتنفيذ بالكامل (لا فراغات بين الإصدارات)؟ */
    fun isExecutable(currentVersion: Int, targetVersion: Int): Boolean =
        plan(currentVersion, targetVersion).let { p ->
            p.isNotEmpty() && p.last().to == targetVersion
        }

    /** خطة استئناف: من آخر خطوة نُفّذت فعليًا. */
    fun resume(lastCompletedTo: Int, targetVersion: Int): List<Step> =
        plan(lastCompletedTo, targetVersion)

    fun stepsCount(): Int = ordered.size
}
