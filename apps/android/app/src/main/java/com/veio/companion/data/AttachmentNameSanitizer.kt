package com.veio.companion.data

/**
 * منظّف أسماء المرفقات قبل الحفظ على الخادم المحلي: إزالة
 * فواصل المسار والنقاط المزدوجة وتحديد الطول، مع الحفاظ على
 * الامتداد. القرار صريح بالاسم الناتج.
 */
class AttachmentNameSanitizer(private val maxLength: Int = 80) {
    init {
        require(maxLength in 8..255) { "طول غير صالح" }
    }

    fun sanitize(raw: String): String {
        if (raw.isBlank()) return defaultName()
        var name = raw.replace("\\", "/")
            .substringAfterLast('/')           // بلا مسارات
            .replace("..", "_")                 // بلا تسلق
            .replace(Regex("[\u0000-\u001f<>:\"|?*]"), "_")
            .trim('.', ' ')                     // بلا نقاط بداية/نهاية
        if (name.isBlank()) return defaultName()
        val ext = name.substringAfterLast('.', "")
        val base = if (ext.isEmpty()) name else name.removeSuffix(".$ext")
        val maxBase = maxLength - (if (ext.isEmpty()) 0 else ext.length + 1)
        val trimmedBase = if (base.length > maxBase) base.take(maxBase) else base
        name = if (ext.isEmpty()) trimmedBase else trimmedBase + "." + ext
        return if (name.isBlank()) defaultName() else name
    }

    /** هل الاسم آمن بعد التنظيف (لا يحتاج تغييرًا آخر)؟ */
    fun isSafe(name: String): Boolean = sanitize(name) == name

    private fun defaultName() = "attachment.bin"
}
