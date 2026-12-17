package com.veio.companion.data

/**
 * تسمية توضيحية لصورة مرفقة (نموذج): تحقق طول، تنظيف أسطر،
 * رفض نص يشبه مفتاح/سر، وتوليد تسمية من اسم الملف.
 */
class PhotoCaptionModel {
    companion object {
        const val MAX_CHARS = 150
    }

    data class Verdict(val ok: Boolean, val cleaned: String, val note: String)

    private val secretLike = Regex("(?i)(sk-|pk-|api[_-]?key|bearer\\s|password\\s*[:=])")

    /** فحص وتنظيف التسمية: فارغة مقبولة (بلا تسمية). */
    fun validate(raw: String?): Verdict {
        if (raw.isNullOrBlank()) return Verdict(true, "", "بلا تسمية — مقبول")
        val flat = raw.replace('\n', ' ').replace('\r', ' ').trim()
        if (flat.isEmpty()) return Verdict(true, "", "بلا تسمية — مقبول")
        if (secretLike.containsMatchIn(flat)) {
            return Verdict(false, "", "تسمية تبدو سرًا — مرفوضة حماية")
        }
        if (flat.length > MAX_CHARS) {
            return Verdict(true, flat.take(MAX_CHARS), "قُصت إلى " + MAX_CHARS)
        }
        return Verdict(true, flat, "مقبولة")
    }

    /** تسمية تلقائية من اسم الملف: بلا امتداد وبلا فواصل تقنية. */
    fun autoFromFileName(displayName: String): String {
        val stem = displayName.substringBeforeLast('.')
        val cleaned = stem.replace(Regex("[_-]+"), " ")
            .replace(Regex("\\s+"), " ").trim()
        return cleaned.take(MAX_CHARS)
    }

    /** هل التسمية تؤثر على قرار الرفع؟ (لا — توصيف فقط) */
    fun affectsUpload(): Boolean = false
}
