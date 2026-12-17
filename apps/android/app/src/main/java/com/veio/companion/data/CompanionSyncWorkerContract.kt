package com.veio.companion.data

/**
 * عقد عامل المزامنة الخلفية (لِـ WorkManager لاحقًا): يحدد ما يجب أن
 * يفعله العامل بالترتيب وما يعيده. الصف JVM خالص — العامل Android
 * سيستهلك هذا العقد دون قرار خاص به.
 */
class CompanionSyncWorkerContract {

    enum class Phase { CHECK_POLICY, POLL_MESSAGES, POLL_NOTIFICATIONS, FLUSH_UPLOADS, REPORT }

    enum class Outcome { COMPLETED, SKIPPED, PARTIAL }

    data class PhaseResult(
        val phase: Phase,
        val outcome: Outcome,
        val itemsProcessed: Int,
        val detail: String
    )

    data class RunInput(
        val policyAllowed: Boolean,
        val skipReason: String?,
        val networkAvailable: Boolean
    )

    /**
     * الترتيب المغلق للمراحل — لا تعيد ترتيبه في العامل.
     * السياسة أولًا: إن منعت، كل المراحل التالية SKIPPED بسببها.
     */
    fun phases(input: RunInput): List<PhaseResult> {
        if (!input.networkAvailable) {
            return Phase.entries.map {
                PhaseResult(it, Outcome.SKIPPED, 0, "لا شبكة")
            }
        }
        if (!input.policyAllowed) {
            val reason = input.skipReason ?: "سياسة الخلفية منعت المزامنة"
            return Phase.entries.map {
                PhaseResult(it, Outcome.SKIPPED, 0, reason)
            }
        }
        // العقد يصف المراحل فقط؛ التنفيذ الفعلي في العامل Android.
        return listOf(
            PhaseResult(Phase.CHECK_POLICY, Outcome.COMPLETED, 0, "مسموح"),
            PhaseResult(Phase.POLL_MESSAGES, Outcome.COMPLETED, 0, "تُنفذ في العامل"),
            PhaseResult(Phase.POLL_NOTIFICATIONS, Outcome.COMPLETED, 0, "تُنفذ في العامل"),
            PhaseResult(Phase.FLUSH_UPLOADS, Outcome.COMPLETED, 0, "تُنفذ في العامل"),
            PhaseResult(Phase.REPORT, Outcome.COMPLETED, 0, "تُنفذ في العامل")
        )
    }

    /** قرار نهائي للجولة: نجاح كامل، جزئي، أو تخطٍّ — من نتائج المراحل. */
    fun summarize(results: List<PhaseResult>): Outcome {
        if (results.isEmpty()) return Outcome.SKIPPED
        return when {
            results.all { it.outcome == Outcome.COMPLETED } -> Outcome.COMPLETED
            results.all { it.outcome == Outcome.SKIPPED } -> Outcome.SKIPPED
            else -> Outcome.PARTIAL
        }
    }

    /** سطر سجل واحد للجولة — يذهب لِـ DeviceEventsJournal. */
    fun journalLine(results: List<PhaseResult>, outcome: Outcome): String {
        val skipped = results.count { it.outcome == Outcome.SKIPPED }
        return "sync=" + outcome.name.lowercase() + ";skipped=" + skipped + "/" + results.size
    }
}
