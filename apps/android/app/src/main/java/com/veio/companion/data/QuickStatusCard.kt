package com.veio.companion.data

/**
 * بطاقة الحالة السريعة: أسطر قصيرة تعرض في الواجهة الرئيسية —
 * الحالة، الخادم، آخر مزامنة، اليوم. نصوص جاهزة بلا حساسيات.
 */
class QuickStatusCard(
    private val widget: WidgetModel = WidgetModel()
) {
    fun lines(nowMs: Long): List<String> {
        val s = widget.state
        val out = mutableListOf<String>()
        out.add("الاتصال: " + s.summary())
        out.add(if (s.serverUp) "الخادم المحلي: يعمل" else "الخادم المحلي: متوقف")
        val m = widget.minutesSinceSync(nowMs)
        out.add(when {
            m < 0 -> "آخر مزامنة: لم تتم بعد"
            m == 0L -> "آخر مزامنة: الآن"
            m < 60 -> "آخر مزامنة: قبل " + m + " دقيقة"
            else -> "آخر مزامنة: قبل " + (m / 60) + " ساعة"
        })
        out.add("مرفقات اليوم: " + s.attachmentsToday)
        return out
    }

    /** لون مقترح للحالة (دلالي فقط): أخضر/أصفر/أحمر. */
    fun statusColor(): String = when (widget.state.conn) {
        WidgetModel.Conn.CONNECTED -> "green"
        WidgetModel.Conn.CONNECTING -> "yellow"
        WidgetModel.Conn.DISCONNECTED -> "red"
    }

    fun hasBlockingIssue(): Boolean =
        widget.state.conn == WidgetModel.Conn.DISCONNECTED && widget.state.serverUp
}
