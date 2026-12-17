package com.veio.companion.data

/**
 * نموذج تفضيل السمة: وضع المستخدم (فاتح/غامق/نظام) + الأولوية
 * عند التعارض مع المجدول + قرارات العرض النهائية.
 */
class ThemePreferenceModel(
    private val scheduler: NightModeScheduler = NightModeScheduler()
) {
    enum class Mode { LIGHT, DARK, SYSTEM }

    var mode: Mode = Mode.SYSTEM
        private set

    var highContrast: Boolean = false
        private set

    fun setMode(m: Mode) { mode = m }
    fun setHighContrast(v: Boolean) { highContrast = v }

    /** القرار النهائي: غامق أم فاتح، مع مراعاة المجدول والنظام. */
    fun resolveDark(minuteOfDay: Int, systemDark: Boolean): Boolean = when (mode) {
        Mode.LIGHT -> false
        Mode.DARK -> true
        Mode.SYSTEM -> scheduler.shouldFollowSystem(true) && (systemDark || scheduler.isActiveAt(minuteOfDay))
    }

    /** نسبة التباين المطلوبة (1.0 عادي، 1.5 عالي التباين). */
    fun contrastFactor(): Double = if (highContrast) 1.5 else 1.0

    /** نص حالة قصير للعرض. */
    fun describe(): String = when (mode) {
        Mode.LIGHT -> "فاتح دائم"
        Mode.DARK -> "غامق دائم"
        Mode.SYSTEM -> "حسب النظام والمجدول"
    }
}
