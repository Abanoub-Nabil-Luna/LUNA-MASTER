package com.veio.companion.data

/**
 * شريحة حالة الخادم المحلي: متصل/يتصل/منفصل مع مؤقت إعادة
 * المحاولة المقرّب للعرض، وتقييد وميض الحالة. مغلق — حالة
 * الاتصال تُمرر من الخارج (ping حقيقي في طبقة أخرى).
 */
class ServerStatusBannerModel(
    private val retryBaseMillis: Long = 2_000
) {
    enum class Status { CONNECTED, CONNECTING, OFFLINE }

    init {
        require(retryBaseMillis > 0) { "أساس إعادة المحاولة موجب" }
    }

    var status: Status = Status.OFFLINE
        private set

    private var failureStreak = 0

    /** تحديث الحالة من نتائج ping الخارجية. */
    fun update(newStatus: Status): Status {
        status = newStatus
        if (newStatus == Status.CONNECTED) failureStreak = 0
        if (newStatus == Status.OFFLINE) failureStreak++
        return status
    }

    /** تأجيل إعادة المحاولة الأسي بحد 30 ثانية. */
    fun retryAfterMillis(): Long {
        val capped = minOf(failureStreak, 5)
        var ms = retryBaseMillis
        repeat(capped) { ms *= 2 }
        return minOf(ms, 30_000L)
    }

    /** نص الشريحة حسب الحالة. */
    fun text(): String = when (status) {
        Status.CONNECTED -> "متصل بالخادم المحلي"
        Status.CONNECTING -> "يتصل بالخادم المحلي…"
        Status.OFFLINE -> "الخادم المحلي غير متاح — إعادة المحاولة بعد " + (retryAfterMillis() / 1000) + " ث"
    }

    /** هل الشريحة ظاهرة أصلًا؟ (المتصلة تخفيها) */
    fun visible(): Boolean = status != Status.CONNECTED

    /** لون دلالي مجرد للعرض (بدون موارد). */
    fun tone(): String = when (status) {
        Status.CONNECTED -> "إيجابي"
        Status.CONNECTING -> "محايد"
        Status.OFFLINE -> "تحذيري"
    }
}
