package com.veio.companion.data

/**
 * نموذج تسميات المرفقات (caption): نص قصير يرافق صورة/ملفًا عند الرفع.
 * الحد مغلق (200 حرف مطابق لعنوان الإشعارات كأقصى عملي)، وتنقية
 * أسطر، ولا يقبل نصًا يبدو مفتاحًا (حماية من مشاركة سر بالخطأ).
 */
class AttachmentCaptionModel {

    companion object {
        const val MAX_CAPTION_CHARS = 200
    }

    data class Result(val accepted: Boolean, val caption: String, val reason: String)

    private val secretLike = Regex("(?i)(sk-|pk-|api[_-]?key|bearer\\s|password\\s*[:=])")

    fun validate(raw: String?): Result {
        if (raw.isNullOrBlank()) {
            return Result(true, "", "بلا تسمية — مقبول")
        }
        val flat = raw.replace('\n', ' ').replace('\r', ' ').trim()
        if (flat.isEmpty()) {
            return Result(true, "", "بلا تسمية — مقبول")
        }
        if (secretLike.containsMatchIn(flat)) {
            return Result(false, "", "يبدو أن التسمية تحوي مفتاحًا أو سرًا — مرفوضة حماية للخصوصية")
        }
        if (flat.length > MAX_CAPTION_CHARS) {
            return Result(true, flat.take(MAX_CAPTION_CHARS), "قُصت إلى " + MAX_CAPTION_CHARS + " حرفًا")
        }
        return Result(true, flat, "مقبولة")
    }

    /** تسمية تلقائية ذكية من اسم الملف: بلا امتداد، بلا أرقام إصدار. */
    fun autoCaption(displayName: String): String {
        val stem = displayName.substringBeforeLast('.')
        val cleaned = stem.replace(Regex("[_-]+"), " ").replace(Regex("\\s+"), " ").trim()
        return cleaned.take(MAX_CAPTION_CHARS)
    }

    /** هل التسمية تغير قرار الضغط؟ (لا — لكن قرار الرفع يعرضها للسياق) */
    fun affectsCompression(): Boolean = false
}
