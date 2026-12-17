package com.veio.companion.data

/**
 * فاحص توافق العميل مع الخادم: يقارن قدرات الخادم المعلنة بمتطلبات
 * العميل ويصدر حكمًا (متوافق / متوافق بتقييد / غير متوافق) بأسباب.
 */
class CompanionCompatChecker {

    enum class Verdict { COMPATIBLE, COMPATIBLE_DEGRADED, INCOMPATIBLE }

    data class Result(val verdict: Verdict, val notes: List<String>)

    /** متطلبات العميل الحالية (ثوابت العقد). */
    data class ClientNeeds(
        val needsAttachments: Boolean,
        val needsNotifications: Boolean,
        val needsBatchBodyBytes: Long
    )

    fun check(c: ServerCapabilitiesModel.Capabilities, n: ClientNeeds): Result {
        val notes = mutableListOf<String>()
        var verdict = Verdict.COMPATIBLE

        if (n.needsAttachments && !c.supportsAttachments) {
            notes.add("الخادم لا يدعم المرفقات — الرفع معطل حتى تحديث الخادم")
            verdict = Verdict.COMPATIBLE_DEGRADED
        }
        if (n.needsAttachments && c.supportsAttachments &&
            c.maxBodyAttachmentsBytes < n.needsBatchBodyBytes
        ) {
            notes.add(
                "سقف دفعة الخادم (" + (c.maxBodyAttachmentsBytes / (1024 * 1024)) +
                    " ميجابايت) أصغر من خطة العميل — ستصغر الدفعات تلقائيًا"
            )
            verdict = Verdict.COMPATIBLE_DEGRADED
        }
        if (n.needsNotifications && !c.supportsNotifications) {
            notes.add("الخادم لا يدعم سجل الإشعارات — السحب معطل")
            verdict = Verdict.COMPATIBLE_DEGRADED
        }
        if (c.serverVersion.isBlank()) {
            notes.add("الخادم لم يعلن نسخته — تابع التحديثات")
        }
        return Result(verdict, notes)
    }

    /** هل نعرض شاشة "يتطلب تحديث الخادم"؟ */
    fun needsServerUpdateScreen(r: Result): Boolean =
        r.verdict == Verdict.INCOMPATIBLE
}
