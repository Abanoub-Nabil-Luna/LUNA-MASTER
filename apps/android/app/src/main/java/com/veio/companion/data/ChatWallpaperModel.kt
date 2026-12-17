package com.veio.companion.data

/**
 * خلفية المحادثة: نمط من مجموعة محصورة محليًا (بلا أصول شبكية)
 * لكل محادثة، مع تعتيم تلقائي في الوضع الغامق وإعادة تعيين. مغلق.
 */
class ChatWallpaperModel(
    private val darkMode: Boolean = false
) {
    val patterns: List<String> = listOf("رمال", "موج", "زخرفة", "نبات", "سادة")

    private val perConversation = HashMap<String, String>()

    init {
        // لا حالة تُطلب في المنشئ — التحقق هنا لتوثيق الثابت.
        require(patterns.isNotEmpty()) { "أنماط موجودة" }
    }

    /** تعيين نمط لمحادثة (يجب أن يكون من المجموعة). */
    fun setWallpaper(conversationId: String, pattern: String): Boolean {
        require(conversationId.isNotBlank()) { "معرف المحادثة مطلوب" }
        if (!patterns.contains(pattern)) return false
        perConversation[conversationId] = pattern
        return true
    }

    /** النمط الفعلي: الخاص بالمحادثة أو «سادة» افتراضيًا. */
    fun effective(conversationId: String): String =
        perConversation[conversationId] ?: "سادة"

    /** مستوى التعتيم: 0.0 في الفاتح، 0.35 في الغامق. */
    fun dimLevel(): Double = if (darkMode) 0.35 else 0.0

    /** إعادة تعيين محادثة إلى الافتراضي. */
    fun reset(conversationId: String): Boolean =
        perConversation.remove(conversationId) != null

    /** عدد المحادثات ذات خلفية مخصصة. */
    fun customizedCount(): Int = perConversation.size
}
