package com.veio.companion.data

/**
 * عدّاد استهلاك بيانات الرفيق (نظام #21).
 *
 * بند "حد البيانات" في الإعدادات بلا قياس لا معنى له: هذا الصف يسجل كل
 * دفعة (رفع/تنزيل) بحسب "يوم" محقون (dayIndex — طبقة التطبيق تمرر
 * رقم اليوم المحلي) ويعطي: إجمالي اليوم، إجمالي نافذة 30 يومًا
 * (نافذة انزلاقية بحذف الأيام القديمة)، ومقارنة بحد المستخدم.
 *
 * الخصوصية: أرقام أحجام فقط — لا محتوى ولا مسارات ولا نصوص.
 */
class DataUsageMeter(
    private val windowDays: Int = 30
) {
    init {
        require(windowDays in 1..365) { "نافذة الأيام بين 1 و 365" }
    }

    private val byDay = HashMap<Long, Long>()

    /** تسجيل استهلاك يوم معين (بايتات موجبة فقط). */
    @Synchronized
    fun record(dayIndex: Long, bytes: Long) {
        require(bytes > 0) { "حجم موجب فقط" }
        byDay[dayIndex] = (byDay[dayIndex] ?: 0L) + bytes
        evictOlderThan(dayIndex)
    }

    /** استهلاك يوم واحد (صفر إن لا شيء). */
    @Synchronized
    fun dayTotal(dayIndex: Long): Long = byDay[dayIndex] ?: 0L

    /** إجمالي النافذة المنزلقة حتى اليوم المعطى. */
    @Synchronized
    fun windowTotal(currentDayIndex: Long): Long =
        ((currentDayIndex - windowDays + 1)..currentDayIndex).sumOf { byDay[it] ?: 0L }

    /** هل تجاوزنا حد المستخدم في نافذة الشهر؟ */
    @Synchronized
    fun overMonthlyLimit(currentDayIndex: Long, limitMb: Int): Boolean {
        require(limitMb > 0) { "الحد موجب" }
        return windowTotal(currentDayIndex) > limitMb.toLong() * 1024 * 1024
    }

    /** متوسط يومي في النافذة (بايتات). */
    @Synchronized
    fun dailyAverage(currentDayIndex: Long): Long = windowTotal(currentDayIndex) / windowDays

    /** أيام نشطة في النافذة (للعرض). */
    @Synchronized
    fun activeDays(currentDayIndex: Long): Int =
        ((currentDayIndex - windowDays + 1)..currentDayIndex).count { (byDay[it] ?: 0L) > 0 }

    @Synchronized
    fun reset() = byDay.clear()

    private fun evictOlderThan(currentDayIndex: Long) {
        val cutoff = currentDayIndex - windowDays
        byDay.keys.removeAll { it < cutoff }
    }
}
