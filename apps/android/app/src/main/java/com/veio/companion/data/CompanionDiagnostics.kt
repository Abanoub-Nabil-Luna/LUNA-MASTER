package com.veio.companion.data

/**
 * تشخيصات رفيق محلية: فحوصات (إذن، مساحة، بطارية) بحالات
 * pass/warn/fail، درجة إجمالية، وتوصيات عربية. بلا شبكة.
 */
class CompanionDiagnostics {
    enum class Result { PASS, WARN, FAIL }

    data class Check(val id: String, val result: Result, val detail: String)

    private val checks = mutableListOf<Check>()

    fun addCheck(id: String, result: Result, detail: String): Boolean {
        if (id.isBlank() || checks.any { it.id == id }) return false
        checks.add(Check(id, result, detail))
        return true
    }

    fun all(): List<Check> = checks.toList()

    fun score(): Int {
        if (checks.isEmpty()) return 0
        var s = 0
        for (c in checks) {
            s += when (c.result) {
                Result.PASS -> 2
                Result.WARN -> 1
                Result.FAIL -> 0
            }
        }
        return (s * 100) / (checks.size * 2)
    }

    fun failures(): List<Check> = checks.filter { it.result == Result.FAIL }

    fun warnings(): List<Check> = checks.filter { it.result == Result.WARN }

    /** تقرير عربي قصير: الدرجة ثم أسباب الفشل. */
    fun report(): String {
        val sb = StringBuilder("درجة التشخيص: ").append(score()).append("%\n")
        val fails = failures()
        if (fails.isEmpty()) sb.append("لا فشل مسجل")
        else fails.forEach { sb.append("فشل: ").append(it.id).append(" — ").append(it.detail).append('\n') }
        return sb.toString().trim()
    }

    fun reset() = checks.clear()
}
