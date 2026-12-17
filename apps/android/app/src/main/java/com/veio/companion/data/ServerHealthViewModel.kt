package com.veio.companion.data

/**
 * عرض حالة صحة الخادم للرفيق: يحول كود (ok/degraded/down)
 * ومدخلات إلى حالة واجهة (لون، نص، هل تظهر بطاقة تفاصيل)،
 * مع تثبيت العرض آخر تغيير ثوانٍ محصورة.
 */
class ServerHealthViewModel(
    private val minRefreshMs: Long = 15_000
) {
    enum class UiState(val label: String, val color: String) {
        OK("سليم", "green"),
        DEGRADED("متدهور", "yellow"),
        DOWN("متوقف", "red"),
        UNKNOWN("غير معروف", "gray")
    }

    var state: UiState = UiState.UNKNOWN
        private set
    var lastUpdateMs = 0L
        private set
    private var details: List<String> = emptyList()

    fun update(code: String, details: List<String>, nowMs: Long): Boolean {
        if (nowMs - lastUpdateMs < minRefreshMs && state != UiState.UNKNOWN) return false
        state = when (code) {
            "ok" -> UiState.OK
            "degraded" -> UiState.DEGRADED
            "down" -> UiState.DOWN
            else -> UiState.UNKNOWN
        }
        this.details = details.filter { it.isNotBlank() }.take(5)
        lastUpdateMs = nowMs
        return true
    }

    fun showDetails(): Boolean = state == UiState.DEGRADED && details.isNotEmpty()

    fun detailsLines(): List<String> = details.toList()

    /** اقتراح إجراء للمستخدم بحسب الحالة. */
    fun suggestedAction(): String = when (state) {
        UiState.OK -> "لا شيء — كل شيء يعمل"
        UiState.DEGRADED -> "افحص التفاصيل أدناه"
        UiState.DOWN -> "شغّل الخادم المحلي على الكمبيوتر"
        UiState.UNKNOWN -> "بانتظار أول فحص…"
    }
}
