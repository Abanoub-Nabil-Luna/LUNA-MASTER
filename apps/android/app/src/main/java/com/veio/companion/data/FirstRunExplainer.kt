package com.veio.companion.data

/**
 * شرح أول تشغيل: قائمة خطوات إعداد مرقمة تتقدم فقط لما يُنجز
 * فعليًا، ويمكن تخطي غير الإلزامي. الشرح بلا استعجال — كل خطوة
 * تعرف لماذا تُطلب.
 */
class FirstRunExplainer {
    enum class StepKind { REQUIRED, OPTIONAL }

    data class Step(val id: String, val title: String, val why: String, val kind: StepKind) {
        var done: Boolean = false
            private set
        fun markDone() { done = true }
    }

    private val steps = mutableListOf(
        Step("eula", "اقرأ واقبل الاتفاقية", "نوضح ماذا يفعل التطبيق وماذا يبقى على جهازك", StepKind.REQUIRED),
        Step("permissions", "منح الأذونات الأساسية", "نطلب فقط ما نستخدمه فعلًا، ويمكن الرفض لاحقًا", StepKind.REQUIRED),
        Step("server", "شغّل الخادم المحلي", "الخادم يعمل على جهاز الكمبيوتر فقط — localhost", StepKind.REQUIRED),
        Step("pair", "امسح رمز الإقران", "يربط هاتفك بالخادم عبر بصمة مفتاح بلا أسرار دائمة", StepKind.OPTIONAL),
        Step("notifications", "فعّل الإشعارات (اختياري)", "بإذنك الصريح، ويمكن إيقافه من الإعدادات", StepKind.OPTIONAL)
    )

    fun all(): List<Step> = steps.toList()

    fun pendingRequired(): List<Step> = steps.filter { it.kind == StepKind.REQUIRED && !it.done }

    fun canFinish(): Boolean = pendingRequired().isEmpty()

    /** التقدم في الإلزامي فقط. */
    fun progressPercent(): Int {
        val req = steps.filter { it.kind == StepKind.REQUIRED }
        if (req.isEmpty()) return 100
        return (req.count { it.done } * 100) / req.size
    }

    fun complete(id: String): Boolean {
        val s = steps.firstOrNull { it.id == id } ?: return false
        s.markDone()
        return true
    }

    /** الخطوة التالية المعروضة للمستخدم. */
    fun nextStep(): Step? = steps.firstOrNull { !it.done }

    fun isOptional(id: String): Boolean =
        steps.firstOrNull { it.id == id }?.kind == StepKind.OPTIONAL
}
