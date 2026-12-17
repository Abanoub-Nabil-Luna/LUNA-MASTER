package com.veio.companion.data

/**
 * استقبال مشاركة من تطبيقات أخرى: نص أو صورة أو ملف بحجم،
 * مدقق وارد صارم (حجم/نوع/نص طويل)، وقرار توجيه (محادثة
 * نشطة/منتقي). كل شيء محلي.
 */
class ShareTargetModel {
    enum class Kind { TEXT, IMAGE, FILE }
    enum class Route { ACTIVE_CHAT, PICKER }

    data class Incoming(val kind: Kind, val sizeBytes: Long, val textLen: Int)

    data class Verdict(val accept: Boolean, val route: Route?, val reason: String)

    private val maxTextLen = 4_000
    private val maxFileBytes = 20L * 1024 * 1024

    fun evaluate(i: Incoming): Verdict {
        return when (i.kind) {
            Kind.TEXT -> {
                if (i.textLen <= 0) Verdict(false, null, "نص فارغ")
                else if (i.textLen > maxTextLen) Verdict(false, null, "نص أطول من الحد")
                else Verdict(true, Route.ACTIVE_CHAT, "نص مقبول")
            }
            Kind.IMAGE -> {
                if (i.sizeBytes <= 0) Verdict(false, null, "حجم غير صالح")
                else if (i.sizeBytes > maxFileBytes) Verdict(false, null, "صورة أكبر من الحد")
                else Verdict(true, Route.ACTIVE_CHAT, "صورة مقبولة")
            }
            Kind.FILE -> {
                if (i.sizeBytes <= 0) Verdict(false, null, "حجم غير صالح")
                else if (i.sizeBytes > maxFileBytes) Verdict(false, null, "ملف أكبر من الحد")
                else Verdict(true, Route.PICKER, "ملف يتطلب اختيار محادثة")
            }
        }
    }

    fun limitsText(): String = "نص حتى " + maxTextLen + " حرفًا، ملفات حتى " + (maxFileBytes / (1024 * 1024)) + " م.ب"
}
