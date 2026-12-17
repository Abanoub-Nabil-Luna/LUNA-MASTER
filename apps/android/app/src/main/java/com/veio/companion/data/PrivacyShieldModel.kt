package com.veio.companion.data

/**
 * درع خصوصية للمعاينات: قناع نص، إخفاء أرقام، تمويه
 * مرفقات في المعاينة، وقواعد لكل جهة اتصال.
 */
class PrivacyShieldModel {
    enum class Mode { FULL, PREVIEW, HIDDEN }

    var mode: Mode = Mode.FULL

    /** قناع نص: يظهر أول حرف من كل كلمة + نجوم. */
    fun maskText(text: String): String {
        val words = text.trim().split(Regex("\\s+")).filter { it.isNotBlank() }
        if (words.isEmpty()) return ""
        return words.joinToString(" ") { w ->
            if (w.length == 1) "*" else w.first() + "*".repeat(w.length - 1)
        }
    }

    /** إخفاء أرقام: كل رقم يصبح #. */
    fun maskDigits(text: String): String =
        text.map { if (it.isDigit()) '#' else it }.joinToString("")

    /** قرار عرض مرفق حسب الوضع والحجم. */
    fun showAttachment(kind: String, sizeBytes: Long): Boolean {
        if (mode == Mode.HIDDEN) return false
        if (mode == Mode.PREVIEW && kind == "audio") return false
        return sizeBytes > 0
    }

    /** قواعد لكل جهة: دائمًا إخفاء محادثاتها في المعاينة. */
    private val alwaysHide = mutableSetOf<String>()

    fun addAlwaysHide(contactId: String): Boolean =
        if (contactId.isNotBlank()) alwaysHide.add(contactId) else false

    fun removeAlwaysHide(contactId: String): Boolean = alwaysHide.remove(contactId)

    fun previewAllowed(contactId: String): Boolean =
        mode != Mode.HIDDEN && contactId !in alwaysHide
}
