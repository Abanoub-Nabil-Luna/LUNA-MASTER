package com.veio.companion.data

/**
 * فقاعة «يكتبون الآن»: تجميع الأسماء النشطة بسقف عرض
 * («أحمد و3 آخرون يكتبون»)، وانتهاء تلقائي بالوقت الممرر.
 * مغلق — أحداث الكتابة تصل من طبقة أخرى.
 */
class TypingBubbleModel(
    private val timeoutMillis: Long = 6_000,
    private val displayCap: Int = 2
) {
    init {
        require(timeoutMillis > 0 && displayCap in 1..5) { "حدود غير منطقية" }
    }

    private val active = LinkedHashMap<String, Long>() // اسم → آخر حدث

    /** حدث كتابة من مستخدم. */
    fun onTyping(name: String, nowMillis: Long): Boolean {
        require(name.isNotBlank()) { "الاسم مطلوب" }
        require(nowMillis >= 0) { "زمن سالب" }
        active.remove(name)
        active[name] = nowMillis
        return true
    }

    /** الأسماء النشطة الآن (ينظف المنتهين). */
    fun activeNames(nowMillis: Long): List<String> {
        val it = active.entries.iterator()
        while (it.hasNext()) {
            if (nowMillis - it.next().value > timeoutMillis) it.remove()
        }
        return active.keys.toList()
    }

    /** نص الفقاعة أو null إن لا أحد يكتب. */
    fun bubbleText(nowMillis: Long): String? {
        val names = activeNames(nowMillis)
        if (names.isEmpty()) return null
        return if (names.size <= displayCap) {
            names.joinToString(" و") + " يكتب" + if (names.size == 1) "" else "ون"
        } else {
            names.take(displayCap).joinToString(" و") + " و" + (names.size - displayCap) + " آخرون يكتبون"
        }
    }

    /** مسح كامل (عند الخروج من المحادثة). */
    fun clear(): Int {
        val n = active.size
        active.clear()
        return n
    }
}
