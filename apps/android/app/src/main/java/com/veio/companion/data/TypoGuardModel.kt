package com.veio.companion.data

/**
 * حارس الأخطاء المطبعية: تصحيح مقترح للكلمات العربية الشائعة
 * بمسافة تحرير (Levenshtein) محدودة بحد صارم. مغلق وقابل للاختبار —
 * لا قوائم شاملة، فقط قاموس موجّه لأكثر الأخطاء تكرارًا.
 */
class TypoGuardModel(
    private val maxDistance: Int = 2,
    private val dictionary: Map<String, String> = DEFAULT_AR
) {
    init {
        require(maxDistance in 1..3) { "حد المسافة غير مسموح" }
        dictionary.forEach { (k, v) ->
            require(k.isNotBlank() && v.isNotBlank()) { "قاموس غير صالح" }
        }
    }

    /** مسافة تحرير كلاسيكية بحساب صفّين. */
    fun editDistance(a: String, b: String): Int {
        if (a == b) return 0
        if (a.isEmpty()) return b.length
        if (b.isEmpty()) return a.length
        var prev = IntArray(b.length + 1) { it }
        var curr = IntArray(b.length + 1)
        for (i in 1..a.length) {
            curr[0] = i
            for (j in 1..b.length) {
                val cost = if (a[i - 1] == b[j - 1]) 0 else 1
                curr[j] = minOf(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
            }
            val tmp = prev; prev = curr; curr = tmp
        }
        return prev[b.length]
    }

    /** أفضل تصحيح للكلمة، أو null إن لم يجد ضمن الحد. */
    fun suggest(word: String): String? {
        val w = word.trim()
        if (w.length < 2) return null
        if (dictionary.containsKey(w)) return null
        var best: String? = null
        var bestDist = Int.MAX_VALUE
        for ((wrong, right) in dictionary) {
            val d = editDistance(w, wrong)
            if (d <= maxDistance && d < bestDist) {
                best = right
                bestDist = d
            }
        }
        return best
    }

    /** تصحيح كلمة داخل نص: يعيد النص مع التصحيحات المطبقة والعدد. */
    fun correctText(text: String): Pair<String, Int> {
        var applied = 0
        val out = text.split(' ').joinToString(" ") { token ->
            val clean = token.trim { !it.isLetter() }
            if (clean.length >= 2) {
                val fix = suggest(clean)
                if (fix != null) {
                    applied++
                    token.replace(clean, fix)
                } else token
            } else token
        }
        return Pair(out, applied)
    }

    companion object {
        /** قاموس موجّه: كتابة شائعة خاطئة → الصواب. */
        val DEFAULT_AR: Map<String, String> = mapOf(
            "انشاء" to "إنشاء",
            "ان شاء" to "إن شاء",
            "لاكن" to "لكن",
            "لكنه" to "لكنه",
            "اللذي" to "الذي",
            "التى" to "التي",
            "الذى" to "الذي",
            "هاذا" to "هذا",
            "هاذه" to "هذه",
            "لأني" to "لأنني",
            "مهمتا" to "مهمتان",
            "متاحفه" to "متاحفه",
            "شكرا" to "شكرًا",
            "عفوا" to "عفوًا",
            "مرحبا" to "مرحبًا",
            "اهلا" to "أهلًا",
            "في الحقيقه" to "في الحقيقة",
            "بالتاكيد" to "بالتأكيد",
            "مسئول" to "مسؤول",
            "مؤكدة" to "مؤكدة"
        )
    }
}
