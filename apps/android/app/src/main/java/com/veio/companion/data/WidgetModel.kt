package com.veio.companion.data

/**
 * نموذج أداة الشاشة الرئيسية (Widget): بيانات العرض فقط
 * (حالة الاتصال، آخر مزامنة، عدّاد مرفقات اليوم) بتحديث
 * محصور التكرار لتوفير البطارية.
 */
class WidgetModel(
    private val minUpdateIntervalMs: Long = 15 * 60_000L
) {
    enum class Conn { DISCONNECTED, CONNECTING, CONNECTED }

    data class State(
        val conn: Conn = Conn.DISCONNECTED,
        val lastSyncMs: Long = 0,
        val attachmentsToday: Int = 0,
        val serverUp: Boolean = false
    ) {
        fun summary(): String = when (conn) {
            Conn.CONNECTED -> "متصل"
            Conn.CONNECTING -> "جارٍ الاتصال…"
            Conn.DISCONNECTED -> "غير متصل"
        }
    }

    var state: State = State()
        private set
    private var lastUpdateMs = 0L

    fun update(newState: State, nowMs: Long): Boolean {
        if (nowMs - lastUpdateMs < minUpdateIntervalMs) return false
        state = newState
        lastUpdateMs = nowMs
        return true
    }

    /** إجبار تحديث عند تغير جوهري (فقد اتصال مثلًا) يتجاوز الفاصل. */
    fun forceUpdate(newState: State) {
        state = newState
    }

    /** هل يجب التحديث الآن (مضى الفاصل أو الحالة قديمة الاتصال)؟ */
    fun shouldRefresh(nowMs: Long): Boolean =
        nowMs - lastUpdateMs >= minUpdateIntervalMs ||
            (state.conn == Conn.DISCONNECTED && state.serverUp)

    fun minutesSinceSync(nowMs: Long): Long =
        if (state.lastSyncMs == 0L) -1 else (nowMs - state.lastSyncMs) / 60_000
}
