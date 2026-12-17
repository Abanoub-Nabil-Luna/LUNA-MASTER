package com.veio.companion.data

/**
 * ساعات الهدوء (نموذج): نطاق زمني يومي مع عبور منتصف الليل،
 * استثناءات جهات، وتحقق «هل الآن في فترة الهدوء؟».
 */
class QuietHoursEditor {
    var startMinute = 22 * 60 // 22:00
        private set
    var endMinute = 7 * 60    // 07:00
        private set
    var enabled = false
        private set
    private val exceptions = mutableSetOf<String>()

    fun configure(enabledOn: Boolean, startH: Int, startM: Int, endH: Int, endM: Int): Boolean {
        if (startH !in 0..23 || endH !in 0..23 || startM !in 0..59 || endM !in 0..59) return false
        enabled = enabledOn
        startMinute = startH * 60 + startM
        endMinute = endH * 60 + endM
        return true
    }

    fun addException(contactId: String): Boolean {
        if (contactId.isBlank()) return false
        return exceptions.add(contactId)
    }

    fun removeException(contactId: String): Boolean = exceptions.remove(contactId)

    fun isException(contactId: String): Boolean = contactId in exceptions

    /** هل الدقيقة الممررة داخل فترة الهدوء؟ يدعم عبور منتصف الليل. */
    fun isQuiet(minuteOfDay: Int): Boolean {
        if (!enabled) return false
        if (minuteOfDay !in 0..1439) return false
        return if (startMinute <= endMinute) {
            minuteOfDay in startMinute until endMinute
        } else {
            minuteOfDay >= startMinute || minuteOfDay < endMinute
        }
    }

    /** قرار إشعار: مسموح إلا إن كان هدوءًا وجهة غير مستثناة. */
    fun shouldNotify(minuteOfDay: Int, contactId: String): Boolean =
        !isQuiet(minuteOfDay) || isException(contactId)

    fun minutesUntilEnd(minuteOfDay: Int): Int {
        if (!isQuiet(minuteOfDay)) return 0
        return (endMinute - minuteOfDay + 1440) % 1440
    }
}
