package com.veio.companion.data

/**
 * موجّه الإشعارات: بعد قرار البوابة (عرض/كتم) يحدد القناة —
 * heads-up فوري، درج صامت، ملخص مكتوم — بحسب الأهمية والتفضيلات
 * والشاشة والهدوء. كل القرارات مغلقة بأسباب عربية.
 */
class CompanionNotificationRouter {

    enum class Channel { HEADS_UP, TRAY_SILENT, DIGEST, DROP }

    data class Route(val channel: Channel, val reason: String)

    data class Context(
        val gateDecision: String,          // نتيجة PushNotificationGate: Show أو Suppress
        val gateReason: String,
        val priority: Int,                 // 0=منخفض 1=عادي 2=عالٍ
        val screenLocked: Boolean,
        val quietHours: Boolean,
        val digestEnabled: Boolean,
        val sourceMuted: Boolean
    )

    fun route(c: Context): Route = when {
        c.sourceMuted && c.digestEnabled ->
            Route(Channel.DIGEST, "مصدر مكتوم — يذهب للملخص اليومي")
        c.sourceMuted ->
            Route(Channel.DROP, "مصدر مكتوم بلا ملخص")
        c.gateDecision != "Show" ->
            Route(Channel.DROP, "البوابة كتمت: " + c.gateReason)
        c.quietHours && c.priority < 2 ->
            Route(if (c.digestEnabled) Channel.DIGEST else Channel.DROP, "ساعات هدوء لأولوية غير عالية")
        c.quietHours ->
            Route(Channel.TRAY_SILENT, "ساعات هدوء لكن أولوية عالية — درج صامت")
        c.screenLocked ->
            Route(Channel.TRAY_SILENT, "الشاشة مقفلة — درج صامت")
        c.priority >= 2 ->
            Route(Channel.HEADS_UP, "أولوية عالية وشاشة نشطة")
        else ->
            Route(Channel.TRAY_SILENT, "أولوية عادية — درج")
    }

    /** هل القناة الموجهة تحتاج صوت/اهتزاز؟ */
    fun needsAlert(channel: Channel): Boolean = channel == Channel.HEADS_UP

    /** وصف القناة بالعربية للعرض في التفضيلات. */
    fun describe(channel: Channel): String = when (channel) {
        Channel.HEADS_UP -> "نافذة فورية أعلى الشاشة"
        Channel.TRAY_SILENT -> "درج الإشعارات بصمت"
        Channel.DIGEST -> "ملخص مكتوم مرة يوميًا"
        Channel.DROP -> "تجاهل كامل"
    }
}
