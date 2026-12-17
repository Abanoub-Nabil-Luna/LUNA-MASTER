package com.veio.companion.data

/**
 * اقتراحات إيموجي (نموذج): ربط كلمات عربية بشمائل جاهزة،
 * تعلم من الاستخدام، وحد اقتراحات. بلا شبكة.
 */
class EmojiSuggestionModel(private val maxSuggestions: Int = 4) {
    init { require(maxSuggestions in 1..10) { "الحد 1..10" } }

    private val mapping = linkedMapOf(
        "شكرًا" to listOf("🙏", "😊"),
        "مبروك" to listOf("🎉", "👏"),
        "حزين" to listOf("😢", "💔"),
        "ضحك" to listOf("😂", "🤣"),
        "حب" to listOf("❤️", "😍"),
        "سلام" to listOf("👋", "🤝")
    )
    private val useCounts = mutableMapOf<String, Int>()

    /** اقتراحات لكلمة معروفة؛ غير معروفة = قائمة فارغة. */
    fun suggest(word: String): List<String> {
        val w = word.trim()
        val list = mapping[w] ?: return emptyList()
        val sorted = list.sortedByDescending { useCounts[it] ?: 0 }
        return sorted.take(maxSuggestions)
    }

    /** تعلم: استخدام شميلة يرفع ترتيبها لاحقًا. */
    fun learn(emoji: String): Boolean {
        if (emoji.isBlank() || emoji.length > 8) return false
        useCounts[emoji] = (useCounts[emoji] ?: 0) + 1
        return true
    }

    /** شمائل مضافة من المستخدم (وسوم جديدة). */
    fun addMapping(word: String, emojis: List<String>): Boolean {
        val w = word.trim()
        if (w.isBlank() || w.length > 20 || emojis.isEmpty()) return false
        if (mapping.containsKey(w)) return false
        val clean = emojis.filter { it.isNotBlank() && it.length <= 8 }.take(6)
        if (clean.isEmpty()) return false
        mapping[w] = clean
        return true
    }

    fun knownWords(): List<String> = mapping.keys.toList()

    fun reset() = useCounts.clear()
}
