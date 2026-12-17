package com.veio.companion.data

/**
 * بوابة معاينة الروابط: لا جلب تلقائي أبدًا، قائمة نطاقات
 * مسموحة للعرض النصي فقط، وإزالة وسوم التتبع utm. مغلق —
 * لا شبكة داخل هذا الكود، القرار فقط.
 */
class LinkPreviewGateModel(
    private val allowedHosts: Set<String> = DEFAULT_HOSTS
) {
    /** قرار المعاينة لرابط في رسالة واردة. */
    enum class Decision { NO_PREVIEW, TEXT_ONLY, TAP_TO_LOAD }

    fun hostOf(rawUrl: String): String {
        val noScheme = rawUrl.trim()
            .removePrefix("https://").removePrefix("http://")
        return noScheme.substringBefore('/').substringBefore(':').lowercase()
    }

    /** التصنيف: خارج القائمة بلا معاينة، داخلها نص فقط، والجلب بنقرة. */
    fun decide(rawUrl: String, userTapped: Boolean): Decision {
        val host = hostOf(rawUrl)
        if (host !in allowedHosts) return Decision.NO_PREVIEW
        return if (userTapped) Decision.TAP_TO_LOAD else Decision.TEXT_ONLY
    }

    /** إزالة وسوم التتبع الشائعة قبل أي عرض أو تخزين. */
    fun stripTracking(rawUrl: String): String {
        if (!rawUrl.contains('?')) return rawUrl
        val parts = rawUrl.split('?', limit = 2)
        if (parts.size < 2) return rawUrl
        val kept = parts[1].split('&').filter { p ->
            val key = p.substringBefore('=').lowercase()
            !TRACKING_KEYS.contains(key)
        }
        return if (kept.isEmpty()) parts[0] else parts[0] + "?" + kept.joinToString("&")
    }

    /** نص مختصر للمعاينة بسقف حروف. */
    fun previewText(title: String, cap: Int = 80): String {
        require(cap > 0) { "سقف غير موجب" }
        val t = title.trim()
        return if (t.length <= cap) t else t.take(cap - 1) + "…"
    }

    companion object {
        private val TRACKING_KEYS = setOf(
            "utm_source", "utm_medium", "utm_campaign", "utm_term",
            "utm_content", "fbclid", "gclid", "ref_src", "ref_url"
        )

        /** نطاقات يُسمح بعرض عنوان نصي منها فقط. */
        val DEFAULT_HOSTS: Set<String> = setOf(
            "localhost", "127.0.0.1", "example.org", "example.com"
        )
    }
}
