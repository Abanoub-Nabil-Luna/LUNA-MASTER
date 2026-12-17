package com.veio.companion.data

/**
 * بوابة حالة الشاشة: تقرر ما إذا كانت التفاعلات المرئية (إشعار منبثق،
 * معاينة وسائط) مناسبة الآن. JVM خالص — حالة الشاشة مدخلة (حقيقية أو
 * من اختبار) وليست قراءة SDK.
 */
class ScreenStateGate {

    enum class Screen { ON_UNLOCKED, ON_LOCKED, OFF }

    data class Decision(val show: Boolean, val reason: String)

    /** إشعار منبثق فوري: فقط عندما الشاشة مفتوحة ومفكوكة أو مطفأة (يوقظ). */
    fun shouldShowHeadsUp(screen: Screen, quietHours: Boolean): Decision = when {
        quietHours -> Decision(false, "ساعات هدوء مفعلة")
        screen == Screen.ON_LOCKED -> Decision(false, "الشاشة مقفلة — الإشعار في درج الإشعارات فقط")
        screen == Screen.ON_UNLOCKED -> Decision(true, "الشاشة نشطة")
        else -> Decision(true, "الشاشة مطفأة — إشعار يوقظ بحسب إعدادات النظام")
    }

    /** تحميل معاينة وسائط كبيرة: ينتظر شاشة نشطة (يوفر بطارية/بيانات). */
    fun shouldPreloadMedia(screen: Screen, onWifi: Boolean): Decision = when {
        screen == Screen.ON_UNLOCKED && onWifi -> Decision(true, "شاشة نشطة وواي فاي")
        screen == Screen.ON_UNLOCKED -> Decision(false, "شاشة نشطة لكن على بيانات الجوال")
        else -> Decision(false, "الشاشة غير نشطة — التأجيل حتى الاستخدام")
    }

    /** هل يُحدث السجل الآن أم يُجمَّع؟ (تحديث السجل مكلف على شاشة مطفأة) */
    fun shouldFlushJournal(screen: Screen, pendingEvents: Int): Boolean = when {
        screen == Screen.OFF -> pendingEvents >= 20 // تجميع حتى كثافة
        else -> true
    }
}
