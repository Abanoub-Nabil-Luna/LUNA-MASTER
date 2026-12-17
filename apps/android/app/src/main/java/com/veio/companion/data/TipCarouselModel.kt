package com.veio.companion.data

/**
 * شرائح نصائح أثناء الاستخدام: قائمة محصورة، تقدم بالسحب،
 * عدم تكرار نصيحة شُوهدت مؤخرًا، وحفظ «لا تظهر مرة أخرى».
 */
class TipCarouselModel(private val minReshowMs: Long = 24 * 60 * 60_000) {
    private val tips = mutableListOf("اسحب لتحديث المحادثة", "اضغط مطولًا لحفظ مرفق", "الوضع الليلي تلقائي ليلًا")
    private val seen = HashMap<Int, Long>()
    private val dismissed = mutableSetOf<Int>()
    private var cursor = 0

    fun count(): Int = tips.size

    fun addTip(text: String): Boolean {
        if (text.isBlank() || text.length > 80) return false
        if (tips.size >= 20) return false
        tips.add(text)
        return true
    }

    /** النصيحة المعروضة الآن: تتقدم عند الطلب وتتجنب المؤجلة حديثًا. */
    fun current(nowMs: Long): String? {
        if (dismissed.size >= tips.size) return null
        var tries = 0
        while (tries < tips.size) {
            val i = ((cursor % tips.size) + tips.size) % tips.size
            val tip = tips[i]
            val last = seen[i]
            val dismissedTip = i in dismissed
            if (!dismissedTip && (last == null || nowMs - last >= minReshowMs)) {
                seen[i] = nowMs
                cursor++
                return tip
            }
            cursor++
            tries++
        }
        return null
    }

    fun dismiss(text: String): Boolean {
        val i = tips.indexOf(text)
        if (i < 0) return false
        dismissed.add(i)
        return true
    }

    fun dismissedCount(): Int = dismissed.size
}
