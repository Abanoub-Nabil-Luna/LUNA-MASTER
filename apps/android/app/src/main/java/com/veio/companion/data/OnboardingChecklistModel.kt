package com.veio.companion.data

/**
 * قائمة إعداد أول للرفيق: بنود مرتبة بإلزامية، تخطي
 * المسموح فقط، وتقدم محسوب، وشرح «لماذا» لكل بند.
 */
class OnboardingChecklistModel {
    data class Task(val id: String, val title: String, val why: String, val skippable: Boolean) {
        var done: Boolean = false
            private set
        var skipped: Boolean = false
            private set

        fun complete() { done = true }
        fun skip() { if (skippable) skipped = true }
    }

    private val tasks = mutableListOf(
        Task("perm_notif", "إذن الإشعارات", "نخبرك بالرسائل الجديدة — اختياري كليًا", true),
        Task("perm_files", "إذن الملفات", "لاختيار مرفقاتك فقط، لا قراءة مخفية", true),
        Task("server_up", "تشغيل الخادم المحلي", "الخادم على كمبيوترك — بلا سحابة", false),
        Task("pair", "مطابقة الجهاز", "ربط آمن بمفتاح سري لا يغادر جهازك", false),
        Task("first_sync", "أول مزامنة", "جلب آخر الرسائل المخزنة محليًا", false)
    )

    fun all(): List<Task> = tasks.toList()

    fun complete(id: String): Boolean {
        val t = tasks.firstOrNull { it.id == id } ?: return false
        t.complete()
        return true
    }

    fun skip(id: String): Boolean {
        val t = tasks.firstOrNull { it.id == id } ?: return false
        val before = t.skipped
        t.skip()
        return t.skipped != before || t.skipped
    }

    /** هل الإعداد مكتمل (كل الإلزامي مُنجز أو مُخطىّ)؟ */
    fun isFinished(): Boolean = tasks.filter { !it.skippable }.all { it.done }

    fun progressPercent(): Int {
        val total = tasks.size
        if (total == 0) return 100
        val advanced = tasks.count { it.done || it.skipped }
        return (advanced * 100) / total
    }

    fun nextPending(): Task? = tasks.firstOrNull { !it.done && !it.skipped }

    fun whyFor(id: String): String? = tasks.firstOrNull { it.id == id }?.why
}
