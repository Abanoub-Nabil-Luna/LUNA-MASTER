package com.veio.companion.data

/**
 * منقّي الخصوصية للمعاينة: قبل عرض نص رسالة أو إشعار على شاشة الرفيق
 * (أو في لقطة مشاركة)، يخفي الأنماط الحساسة: أرقام هاتف، بريد، أرقام
 * بطاقات، أكواد تحقق، مفاتيح API. القرار مغلق بالأدوات النصية.
 */
class CompanionPrivacyRedactor {

    private val phoneRegex = Regex("(?:\\+?966|0)?5\\d{8}")           // هاتف سعودي شائع
    private val emailRegex = Regex("[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}")
    private val cardRegex = Regex("\\b(?:\\d[ -]?){13,16}\\b")              // بطاقة 13-16 رقمًا
    private val otpRegex = Regex("\\b\\d{4,8}\\b(?=[^\\d]*(?:رمز|كود|كلمة|$))")  // أكواد 4-8 قرب كلمات
    private val apiKeyRegex = Regex("\\b(?:sk|pk|api)[-_][A-Za-z0-9]{8,}\\b")
    private val ibanRegex = Regex("\\bSA\\d{2}[A-Z0-9]{4}\\d{16}\\b")

    data class Redaction(val original: String, val redacted: String, val hits: Int)

    /** ينقّي نصًا واحدًا ويعيد الأصل + المنقّى + عدد الإصابات. */
    fun redact(text: String): Redaction {
        var t = text
        var hits = 0
        for (r in listOf(ibanRegex, cardRegex, apiKeyRegex, emailRegex, phoneRegex)) {
            val m = r.findAll(t).toList()
            hits += m.size
            t = r.replace(t) { it.value.take(2) + "•".repeat(maxOf(3, (it.value.length - 2).coerceAtMost(8))) }
        }
        // أكواد التحقق فقط إذا سبقت بكلمات دلالة أو في نهاية النص.
        val otpMatches = otpRegex.findAll(t).toList()
        hits += otpMatches.size
        t = otpRegex.replace(t) { "•".repeat(it.value.length) }
        return Redaction(original = text, redacted = t, hits = hits)
    }

    /** قرار: هل النص آمن للعرض في لقطة شاشة مشارَكة؟ (بلا إصابات، أو منقّى كاملًا) */
    fun safeForSharing(text: String): String = redact(text).redacted

    /** تنقية قائمة أسطر دفعة واحدة. */
    fun redactLines(lines: List<String>): List<String> = lines.map { redact(it).redacted }

    /** عدد الحساسات في نص (للتحذير قبل النسخ إلى الحافظة). */
    fun sensitivityCount(text: String): Int = redact(text).hits
}
