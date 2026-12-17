package com.veio.companion.data

/**
 * خطة تراجع عامة: خطوات مُسجلة بعكسها، تنفيذ تراجع بحد
 * محاولات، وتقرير نصي. يعمل مع أي خطوات مُمررة.
 */
class RollbackPlan(private val maxRollbackSteps: Int = 10) {
    data class Entry(val doDesc: String, val undoDesc: String, var done: Boolean = false)

    private val entries = mutableListOf<Entry>()

    fun record(doDesc: String, undoDesc: String): Boolean {
        if (doDesc.isBlank() || undoDesc.isBlank()) return false
        if (entries.size >= 50) return false
        entries.add(Entry(doDesc, undoDesc))
        return true
    }

    fun markDone(index: Int): Boolean {
        if (index !in entries.indices) return false
        entries[index].done = true
        return true
    }

    /** أوامر التراجع للخطوات المكتملة فقط، بالعكس. */
    fun undoCommands(): List<String> =
        entries.filter { it.done }.reversed().map { it.undoDesc }.take(maxRollbackSteps)

    fun executedCount(): Int = entries.count { it.done }

    fun report(): String {
        val n = executedCount()
        return if (n == 0) "لا خطوات منفذة — لا شيء للتراجع"
        else "منفذ: " + n + " | تراجع متاح: " + undoCommands().size + " خطوة"
    }
}
