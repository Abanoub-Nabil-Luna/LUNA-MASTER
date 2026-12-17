package com.veio.companion.data

/**
 * خطة التعطل: يدير تعدد عناوين للخادم المحلي (نفس الجهاز بعناوين
 * مختلفة) ويقرر التبديل بعد عتبة فشل متتالية، مع عودة تلقائية
 * للعنوان الأساسي عند شفائه — بلا شبكة هنا: نتائج المحاولات مدخلة.
 */
class ServerFailoverPlanner(
    private val switchAfterFailures: Int = 3
) {
    data class Endpoint(val name: String, val address: String, val isPrimary: Boolean)

    private val endpoints = mutableListOf<Endpoint>()
    private var activeName: String? = null
    private var consecutiveFailures = 0

    fun add(e: Endpoint): Boolean {
        if (e.name.isBlank() || e.address.isBlank()) return false
        if (endpoints.any { it.name == e.name }) return false
        // أساس واحد فقط.
        if (e.isPrimary && endpoints.any { it.isPrimary }) return false
        endpoints.add(e)
        if (activeName == null) activeName = e.name
        return true
    }

    fun active(): Endpoint? = endpoints.firstOrNull { it.name == activeName }

    fun all(): List<Endpoint> = endpoints.toList()

    /** نتيجة محاولة على النشط: success / failure. */
    data class Outcome(val switched: Boolean, val activeName: String?, val reason: String)

    fun onSuccess(): Outcome {
        consecutiveFailures = 0
        // عودة تلقائية للأساس إن كنا على بديل.
        val primary = endpoints.firstOrNull { it.isPrimary }
        return if (primary != null && activeName != primary.name) {
            activeName = primary.name
            Outcome(true, primary.name, "شفاء الأساس — عودة تلقائية")
        } else {
            Outcome(false, activeName, "استمرار على نفس العنوان")
        }
    }

    fun onFailure(): Outcome {
        consecutiveFailures++
        val next = nextCandidate()
        return if (consecutiveFailures >= switchAfterFailures && next != null) {
            activeName = next.name
            consecutiveFailures = 0
            Outcome(true, next.name, "فشل متكرر — تبديل إلى " + next.name)
        } else {
            Outcome(false, activeName, "فشل " + consecutiveFailures + " من " + switchAfterFailures)
        }
    }

    fun failuresSoFar(): Int = consecutiveFailures

    private fun nextCandidate(): Endpoint? {
        val idx = endpoints.indexOfFirst { it.name == activeName }
        if (idx < 0 || endpoints.size < 2) return null
        return endpoints[(idx + 1) % endpoints.size]
    }
}
