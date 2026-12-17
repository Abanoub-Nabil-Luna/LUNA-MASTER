package com.veio.companion.data

/**
 * منتقي الملصقات: فئات محصورة، ملصقات مستخدمة حديثًا بسقف،
 * وترتيب عرض بالأحدث استخدامًا. مغلق وقابل للاختبار.
 */
class StickerPickerModel(
    private val recentsCap: Int = 24
) {
    init {
        require(recentsCap in 1..100) { "سقف الأحدث غير منطقي" }
    }

    private val recents = LinkedHashMap<String, Long>()
    private var clock: Long = 0

    /** فئات الملصقات المسموحة (محصورة، بلا تحميل شبكي). */
    fun categories(): List<String> = listOf("ابتسامات", "تحية", "عمل", "أفكار", "حواديث")

    /** اختيار ملصق: يتصدر الأحدث ويحذف ما تجاوز السقف. */
    fun onPicked(stickerId: String): List<String> {
        require(stickerId.isNotBlank()) { "معرف الملصق مطلوب" }
        clock++
        recents.remove(stickerId)
        recents[stickerId] = clock
        while (recents.size > recentsCap) {
            val eldest = recents.entries.iterator()
            eldest.next()
            eldest.remove()
        }
        return recents.keys.toList()
    }

    /** الأحدث لعرض الشبكة العلوية. */
    fun recents(): List<String> = recents.keys.toList()

    /** مسح سجل الأحدث (تفضيل خصوصية). */
    fun clearRecents(): Boolean {
        recents.clear()
        return true
    }

    /** شبكة الفئة: أرقام ملصقات ثابتة بالفئة (بلا أصول شبكية). */
    fun gridFor(category: String): List<String> {
        require(categories().contains(category)) { "فئة غير معروفة" }
        val base = when (category) {
            "ابتسامات" -> "smile"
            "تحية" -> "hello"
            "عمل" -> "work"
            "أفكار" -> "idea"
            else -> "gossip"
        }
        return (1..12).map { base + "_" + it.toString().padStart(2, '0') }
    }
}
