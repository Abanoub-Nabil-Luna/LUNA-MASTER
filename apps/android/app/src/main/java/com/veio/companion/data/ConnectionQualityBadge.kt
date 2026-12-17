package com.veio.companion.data

/**
 * شارة جودة الاتصال: تحول مؤشرات (متوسط زمن، فشل متتالي) إلى شارة
 * مغلقة بلون نصي ووصف عربي — للعرض الدائم في الشريط العلوي.
 */
class ConnectionQualityBadge {

    enum class Level { GREEN, YELLOW, ORANGE, RED, GRAY }

    data class Badge(val level: Level, val label: String, val detail: String)

    fun compute(avgLatencyMs: Long?, consecutiveFailures: Int, serverReachable: Boolean): Badge = when {
        !serverReachable -> Badge(Level.RED, "غير متصل", "الخادم لا يستجيب الآن")
        consecutiveFailures >= 3 -> Badge(Level.ORANGE, "متذبذب", "فشل " + consecutiveFailures + " مرات متتالية")
        avgLatencyMs == null -> Badge(Level.GRAY, "بدون قياس", "لا بيانات زمن بعد")
        avgLatencyMs <= 150 -> Badge(Level.GREEN, "ممتاز", "زمن الاستجابة " + avgLatencyMs + " مللي")
        avgLatencyMs <= 500 -> Badge(Level.YELLOW, "جيد", "زمن الاستجابة " + avgLatencyMs + " مللي")
        else -> Badge(Level.ORANGE, "بطيء", "زمن الاستجابة " + avgLatencyMs + " مللي")
    }
}
