package com.veio.companion.data

/**
 * سياسة حماية اللقطات: تحدد الشاشات التي يجب منع التقاطها (FLAG_SECURE
 * في طبقة Android) — قائمة الشاشات الحساسة مغلقة، والقرار يعود
 * لمستوى حساسية المحتوى المعروض.
 */
class ScreenshotGuardPolicy {

    enum class Screen { CHAT, GALLERY, DIAGNOSTICS, SETTINGS, ONBOARDING, PAIRING }

    data class Decision(val secure: Boolean, val reason: String)

    /** قرار لكل شاشة. */
    fun decide(screen: Screen, sensitiveContentVisible: Boolean): Decision = when (screen) {
        Screen.PAIRING -> Decision(true, "شاشة كود الإقران — حساسة دائمًا")
        Screen.CHAT -> if (sensitiveContentVisible)
            Decision(true, "محادثة فيها محتوى حساس")
        else Decision(false, "محادثة عادية — اللقطات مسموحة")
        Screen.GALLERY -> Decision(true, "معرض مرفقات — حساس افتراضيًا")
        Screen.DIAGNOSTICS -> Decision(false, "تشخيص بلا محتوى مستخدم")
        Screen.SETTINGS -> Decision(false, "إعدادات غير حساسة")
        Screen.ONBOARDING -> Decision(false, "شاشة إعداد تعليمية")
    }

    /** قائمة الشاشات الآمنة من اللقطات دومًا. */
    fun alwaysSecure(): List<Screen> = listOf(Screen.PAIRING, Screen.GALLERY)

    /** نص للمستخدم عند دخول شاشة محمية. */
    fun notice(screen: Screen): String? = when {
        decide(screen, sensitiveContentVisible = true).secure ->
            "هذه الشاشة محمية — لا يمكن التقاطها أو تصويرها بلقطة شاشة"
        else -> null
    }
}
