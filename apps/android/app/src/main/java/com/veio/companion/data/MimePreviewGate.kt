package com.veio.companion.data

/**
 * بوابة معاينة مرفقات (نموذج): قرار عرض مصغرة/أيقونة/حجب
 * حسب النوع والحجم ووضع الخصوصية الحالي، بلا فك شيفرة.
 */
class MimePreviewGate {
    enum class Decision { THUMBNAIL, ICON, BLOCK }

    enum class PrivacyMode { NORMAL, MASKED }

    var privacyMode: PrivacyMode = PrivacyMode.NORMAL

    private val thumbnailKinds = setOf("image")
    private val knownKinds = setOf("image", "audio", "file", "video")

    /** قرار العرض: صورة→مصغرة، معروف→أيقونة، مجهول→حجب. */
    fun decide(kind: String, sizeBytes: Long, maxPreviewBytes: Long = 25 * 1024 * 1024L): Decision {
        if (kind !in knownKinds) return Decision.BLOCK
        if (sizeBytes <= 0 || sizeBytes > maxPreviewBytes) return Decision.BLOCK
        if (privacyMode == PrivacyMode.MASKED && kind in thumbnailKinds) {
            return Decision.ICON // قناع الخصوصية: أيقونة بدل مصغرة
        }
        return if (kind in thumbnailKinds) Decision.THUMBNAIL else Decision.ICON
    }

    /** تسمية عربية آمنة للنوع. */
    fun labelFor(kind: String): String = when (kind) {
        "image" -> "صورة"
        "audio" -> "صوت"
        "video" -> "فيديو"
        "file" -> "ملف"
        else -> "غير معروف"
    }

    /** هل يُعرض حجم المرفق في الشارة؟ (حتى 999 ميغابايت) */
    fun showSizeBadge(sizeBytes: Long): Boolean =
        sizeBytes in 1..(999L * 1024 * 1024)
}
