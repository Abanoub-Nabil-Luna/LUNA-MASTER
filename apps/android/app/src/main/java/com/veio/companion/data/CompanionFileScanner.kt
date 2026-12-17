package com.veio.companion.data

/**
 * فاحص ملفات قبل الإرسال للخادم المحلي: يمنع الملفات التنفيذية
 * والمخفية والروابط الرمزية، ويفرض حدي الحجم والامتداد المسموح.
 * ليس مضاد فيروسات — بوابة أولية تقلل سطح الهجوم قبل أي رفع.
 */
class CompanionFileScanner(
    private val maxBytes: Long = 20L * 1024 * 1024,
    private val allowedExtensions: Set<String> =
        setOf("jpg", "jpeg", "png", "gif", "webp", "pdf", "txt", "md", "csv", "zip", "mp3", "m4a", "wav", "ogg")
) {
    sealed class Verdict {
        object Accept : Verdict()
        data class Reject(val reason: String) : Verdict()
    }

    fun scan(name: String, sizeBytes: Long, isHidden: Boolean, isSymlink: Boolean): Verdict {
        if (name.isBlank()) return Verdict.Reject("اسم الملف فارغ")
        if (name.length > 255) return Verdict.Reject("اسم الملف طويل جدًا")
        if (name.contains('/') || name.contains('\\')) return Verdict.Reject("اسم الملف يحتوي فاصل مسار")
        if (name.startsWith(".")) return Verdict.Reject("ملف مخفي")
        if (isHidden) return Verdict.Reject("ملف مخفي")
        if (isSymlink) return Verdict.Reject("رابط رمزي مرفوض")
        if (sizeBytes <= 0) return Verdict.Reject("حجم غير صالح")
        if (sizeBytes > maxBytes) return Verdict.Reject("الحجم يتجاوز الحد الأقصى")
        val ext = name.substringAfterLast('.', "").lowercase()
        if (ext.isEmpty()) return Verdict.Reject("بلا امتداد")
        if (ext !in allowedExtensions) return Verdict.Reject("امتداد غير مسموح: " + ext)
        if (ext in setOf("exe", "apk", "sh", "bat", "cmd", "js", "vbs", "scr", "dll")) {
            return Verdict.Reject("ملف تنفيذي مرفوض")
        }
        return Verdict.Accept
    }

    fun allowedList(): List<String> = allowedExtensions.sorted()

    fun maxBytesValue(): Long = maxBytes
}
