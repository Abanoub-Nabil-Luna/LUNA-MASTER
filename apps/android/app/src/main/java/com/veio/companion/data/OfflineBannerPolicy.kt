package com.veio.companion.data

/**
 * لافتة عدم الاتصال: تقرر متى تظهر (بلا شبكة، أو انقطاع مؤكد بعد
 * محاولات) ومتى تخفى، مع هستيريسس (لا وميض عند التذبذب). JVM خالص.
 */
class OfflineBannerPolicy(
    private val confirmAfterMs: Long = 10_000,
    private val hideAfterMs: Long = 5_000
) {
    enum class Banner { NONE, CONNECTING, OFFLINE }

    private var shownAtMs = 0L
    private var state = Banner.NONE

    /** تحديث: هل الشبكة متاحة الآن؟ */
    fun update(networkUp: Boolean, nowMs: Long): Banner {
        return when {
            networkUp -> {
                if (state != Banner.NONE && nowMs - shownAtMs >= hideAfterMs) {
                    state = Banner.NONE
                }
                state
            }
            state == Banner.NONE -> {
                state = Banner.CONNECTING
                shownAtMs = nowMs
                state
            }
            state == Banner.CONNECTING && nowMs - shownAtMs >= confirmAfterMs -> {
                state = Banner.OFFLINE
                state
            }
            else -> state
        }
    }

    fun current(): Banner = state

    fun text(b: Banner): String = when (b) {
        Banner.NONE -> ""
        Banner.CONNECTING -> "جاري الاتصال بالخادم…"
        Banner.OFFLINE -> "لا اتصال بالخادم — سيكمل كل شيء عند العودة"
    }
}
