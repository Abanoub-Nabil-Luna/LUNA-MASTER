package com.veio.companion.data

/**
 * مشغّل خطة ترحيل التخزين: يأخذ خطوات StorageMigrationPlanner
 * وينفذها تسلسليًا بحالة لكل خطوة (نجاح/فشل)، ويتوقف عند أول
 * فشل، ويسجل خطة تراجع. التنفيذ الفعلي عبر callbacks مُمررة.
 */
class StorageMigrationRunner {
    enum class StepState { PENDING, RUNNING, DONE, FAILED }

    data class StepResult(val from: Int, val to: Int, val state: StepState, val error: String = "")

    private val results = mutableListOf<StepResult>()

    fun resultsSoFar(): List<StepResult> = results.toList()

    /**
     * تنفيذ خطة: كل خطوة دالة (from,to)→Boolean (نجاح/فشل).
     * يتوقف عند أول فشل. يعيد true عند اكتمال الخطة.
     */
    fun run(steps: List<StorageMigrationPlanner.Step>, execute: (Int, Int) -> Boolean): Boolean {
        results.clear()
        for (s in steps) {
            results.add(StepResult(s.from, s.to, StepState.RUNNING))
            val ok = try { execute(s.from, s.to) } catch (t: Throwable) { false }
            val last = results.removeAt(results.size - 1)
            results.add(if (ok) last.copy(state = StepState.DONE) else last.copy(state = StepState.FAILED, error = "فشلت خطوة " + s.from + "→" + s.to))
            if (!ok) return false
        }
        return true
    }

    fun completedCount(): Int = results.count { it.state == StepState.DONE }

    fun lastFailure(): StepResult? = results.lastOrNull { it.state == StepState.FAILED }

    /** خطوات التراجع: عكس الخطوات المكتملة (الأحدث أولًا). */
    fun rollbackPlan(): List<StorageMigrationPlanner.Step> =
        results.filter { it.state == StepState.DONE }
            .sortedByDescending { it.to }
            .map { StorageMigrationPlanner.Step(it.to, it.from, "تراجع") }
}
