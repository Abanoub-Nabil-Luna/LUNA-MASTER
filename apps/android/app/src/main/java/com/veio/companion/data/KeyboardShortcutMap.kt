package com.veio.companion.data

/**
 * اختصارات لوحة المفاتيح للرفيق (لكمبيوتر متصل أو لوحة خارجية):
 * جدول مفتاح→أمر محصور، وتسلسل مفاتيح بسيط (Ctrl+X).
 */
class KeyboardShortcutMap {
    data class Combo(val ctrl: Boolean, val alt: Boolean, val shift: Boolean, val key: String)

    private val map = linkedMapOf(
        "Ctrl+N" to "رسالة جديدة",
        "Ctrl+K" to "بحث",
        "Ctrl+U" to "رفع مرفق",
        "Ctrl+Shift+M" to "كتم المحادثة",
        "Alt+1" to "انتقال لتبويب المحادثات"
    )

    fun labelFor(combo: Combo): String? {
        val sb = StringBuilder()
        if (combo.ctrl) sb.append("Ctrl+")
        if (combo.alt) sb.append("Alt+")
        if (combo.shift) sb.append("Shift+")
        sb.append(combo.key)
        return map[sb.toString()]
    }

    fun all(): Map<String, String> = map.toMap()

    fun commandCount(): Int = map.size

    fun isReserved(key: String): Boolean = map.keys.any { it.endsWith("+" + key) || it == key }
}
