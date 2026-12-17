package com.veio.companion.data

/**
 * سياسة رفع مرفق إلى نقطة النهاية المحلية: أنواع مسموحة
 * بالامتداد، حد حجم 10MB، تصنيف (صورة/ملف/صوت)، وتوليد
 * رأس طلب آمن. لا شبكة هنا — تحقق وبناء فقط.
 */
class LocalUploadPolicy {
    data class Rule(val kind: String, val extensions: Set<String>, val maxBytes: Long)

    private val rules = listOf(
        Rule("image", setOf("jpg", "jpeg", "png", "webp"), 10 * 1024 * 1024L),
        Rule("audio", setOf("ogg", "mp3", "wav", "m4a"), 20 * 1024 * 1024L),
        Rule("file", setOf("pdf", "txt", "docx"), 10 * 1024 * 1024L)
    )

    /** تصنيف ملف باسمه؛ غير معروف يعيد null. */
    fun classify(fileName: String): Pair<String, Long>? {
        val dot = fileName.lastIndexOf('.')
        if (dot < 0 || dot == fileName.length - 1) return null
        val ext = fileName.substring(dot + 1).lowercase()
        for (r in rules) if (ext in r.extensions) return Pair(r.kind, r.maxBytes)
        return null
    }

    /** فحص كامل قبل الرفع: اسم + حجم. يرجع سبب الرفض بالعربية. */
    fun check(fileName: String, sizeBytes: Long): String? {
        if (fileName.isBlank()) return "اسم ملف فارغ"
        if (sizeBytes <= 0) return "حجم غير صالح"
        val c = classify(fileName) ?: return "نوع ملف غير مسموح"
        if (sizeBytes > c.second) {
            return "حجم أكبر من حد " + c.first + " (" + c.second + " بايت)"
        }
        return null // مسموح
    }

    /** رأس طلب POST آمن إلى نقطة النهاية المحلية. */
    fun buildRequestHeaders(fileName: String, sizeBytes: Long): Map<String, String>? {
        if (check(fileName, sizeBytes) != null) return null
        val kind = classify(fileName)!!.first
        return mapOf(
            "Content-Type" to "application/octet-stream",
            "X-Attachment-Name" to fileName,
            "X-Attachment-Kind" to kind,
            "Content-Length" to sizeBytes.toString()
        )
    }
}
