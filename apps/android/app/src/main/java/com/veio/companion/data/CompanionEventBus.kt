package com.veio.companion.data

/**
 * ناقل أحداث داخلي للرفيق: صفوف القرار تنشر أحداثًا، والمستمعون
 * (واجهة، سجل، تشخيص) يشتركون. JVM خالص — بلا مقابس ولا خيوط:
 * النداء متزامن داخل نفس السلسلة، والحد الأقصى للمشتركين والأحداث
 * مغلقة لمنع التسرب.
 */
class CompanionEventBus(
    private val maxListeners: Int = 8,
    private val maxHistory: Int = 100
) {
    enum class Type {
        CONNECTION_CHANGED, UPLOAD_QUEUED, UPLOAD_DONE, UPLOAD_FAILED,
        NOTIFICATION_SHOWN, NOTIFICATION_SUPPRESSED, SYNC_DECIDED,
        POLICY_BLOCKED, PAIRING_DONE, QUOTA_BLOCKED
    }

    data class Event(
        val type: Type,
        val atMs: Long,
        val detail: String
    )

    interface Listener {
        fun onEvent(e: Event)
    }

    private val listeners = LinkedHashSet<Listener>()
    private val history = ArrayDeque<Event>()

    fun subscribe(l: Listener): Boolean {
        if (listeners.size >= maxListeners) return false
        return listeners.add(l)
    }

    fun unsubscribe(l: Listener): Boolean = listeners.remove(l)

    fun listenerCount(): Int = listeners.size

    /** ينشر حدثًا: يصل لكل المشتركين، ويُحفظ بالسجل الداخلي (آخر maxHistory). */
    fun publish(type: Type, atMs: Long, detail: String) {
        val e = Event(type, atMs, detail.take(200))
        history.addLast(e)
        while (history.size > maxHistory) history.removeFirst()
        for (l in listeners.toList()) { // نسخة: مستمر قد يشترك/يلغي أثناء النشر
            try {
                l.onEvent(e)
            } catch (t: Throwable) {
                // مستمر مكسور لا يوقف النشر — عزل الأخطاء هدف الناقل.
            }
        }
    }

    fun recentEvents(): List<Event> = history.toList()

    fun countByType(type: Type): Int = history.count { it.type == type }

    /** آخر حدث من نوع معين أو null. */
    fun lastOf(type: Type): Event? = history.lastOrNull { it.type == type }

    fun clear() {
        history.clear()
    }
}
