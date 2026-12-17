package com.veio.companion.data

/**
 * مقياس عبارة مرور النسخ الاحتياطي: قوة العبارة (طول، تنوع
 * أحرف، كلمات شائعة) بنقاط 0..4 وتسميات عربية — مغلق وبلا
 * شبكة ولا تشفير فعلي هنا.
 */
class PassphraseMeterModel(
    private val commonWords: Set<String> = DEFAULT_COMMON
) {
    /** النتيجة 0..4: طول + تنوع + عقوبات. */
    fun score(passphrase: String): Int {
        require(passphrase.length <= 256) { "عبارة طويلة جدًا" }
        if (passphrase.isEmpty()) return 0
        var s = 0
        if (passphrase.length >= 8) s++
        if (passphrase.length >= 14) s++
        val classes = countClasses(passphrase)
        if (classes >= 2) s++
        if (classes >= 3) s++
        val lower = passphrase.lowercase()
        if (commonWords.any { lower.contains(it) }) s -= 1
        if (isRepeated(passphrase)) s -= 2
        return s.coerceIn(0, 4)
    }

    /** تسمية عربية للنتيجة. */
    fun label(score: Int): String = when (score) {
        0 -> "ضعيفة جدًا"
        1 -> "ضعيفة"
        2 -> "مقبولة"
        3 -> "جيدة"
        else -> "قوية"
    }

    /** قواعد محددة ناقصة للنص الإرشادي. */
    fun advice(passphrase: String): List<String> {
        val out = ArrayList<String>()
        if (passphrase.length < 14) out.add("أضف كلمات لتصبح 14 حرفًا فأكثر")
        val classes = countClasses(passphrase)
        if (classes < 2) out.add("اخلط حروفًا وأرقامًا أو رموزًا")
        val lower = passphrase.lowercase()
        if (commonWords.any { lower.contains(it) }) out.add("تجنب الكلمات الشائعة")
        return out
    }

    /** هل العبارة مقبولة للنسخ الاحتياطي؟ (2 فأكثر) */
    fun acceptable(passphrase: String): Boolean = score(passphrase) >= 2

    private fun countClasses(p: String): Int {
        var c = 0
        if (p.any { it.isLetter() }) c++
        if (p.any { it.isDigit() }) c++
        if (p.any { !it.isLetterOrDigit() }) c++
        return c
    }

    private fun isRepeated(p: String): Boolean {
        if (p.length < 4) return false
        val unit = p.substring(0, p.length / 2)
        return unit.length >= 2 && p == unit + unit
    }

    companion object {
        val DEFAULT_COMMON: Set<String> = setOf(
            "123456", "password", "كلمة", "السر", "روبوت", "لونا", "veio"
        )
    }
}
