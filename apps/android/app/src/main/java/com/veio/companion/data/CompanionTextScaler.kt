package com.veio.companion.data

/**
 * مقياس نص إتاحة الوصول: يحول تفضيل حجم الخط (0 صغير..4 كبير جدًا)
 * إلى معاملات مغلقة، ويقرر متى تختصر التسميات الطويلة لتناسب الحجم.
 */
class CompanionTextScaler {

    enum class Size(val label: String) {
        SMALL("صغير"), NORMAL("عادي"), LARGE("كبير"), XL("كبير جدًا"), XXL("أقصى")
    }

    /** معامل الخط من المستوى — حدود مغلقة لكل مستوى. */
    fun scaleFor(level: Int): Float = when (level) {
        0 -> 0.85f
        1 -> 1.0f
        2 -> 1.2f
        3 -> 1.45f
        4 -> 1.7f
        else -> 1.0f // خارج النطاق: عادي — بلا انهيار
    }

    fun sizeFor(level: Int): Size = when (level) {
        0 -> Size.SMALL; 1 -> Size.NORMAL; 2 -> Size.LARGE; 3 -> Size.XL
        4 -> Size.XXL; else -> Size.NORMAL
    }

    /** أقصى أحرف للسطر بحسب المستوى (كبير = أسطر أقصر). */
    fun maxLineChars(level: Int): Int = when (level) {
        0 -> 48; 1 -> 42; 2 -> 36; 3 -> 30; 4 -> 26; else -> 42
    }

    /** يقص سطرًا للعرض بحسب المستوى (مع علامة قص). */
    fun fitLine(text: String, level: Int): String {
        val max = maxLineChars(level)
        val t = text.trim()
        return if (t.length <= max) t else t.take(max - 1) + "…"
    }

    /** هل يحتاج المستوى تباعد أسطر إضافي؟ (كبير فأعلى) */
    fun needsExtraSpacing(level: Int): Boolean = level >= 3
}
