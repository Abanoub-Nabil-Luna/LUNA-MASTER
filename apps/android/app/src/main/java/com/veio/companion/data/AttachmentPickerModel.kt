package com.veio.companion.data

/** مرشح ملف قبل إضافته للرسالة — قرارات نقية بلا وصول لملفات أو شبكة. */
data class AttachmentCandidate(
    val displayName: String,
    val declaredMime: String,
    val sizeBytes: Long,
    val magicBytes: ByteArray = ByteArray(0)
)

/** مرفق مُختار: وصف فقط — المحتوى يبقى عند المستضيف حتى لحظة التجهيز والرفع. */
data class PickedAttachment(
    val fileName: String,
    val mime: String,
    val sizeBytes: Long
)

sealed class AttachmentPickResult {
    data class Accepted(val attachment: PickedAttachment) : AttachmentPickResult()
    data class Rejected(val reason: String) : AttachmentPickResult()
}

/**
 * نموذج اختيار مرفقات الشات (نظام #21): يطبق حدود الخادم مسبقًا بأضيق حدود
 * العميل — قائمة الشات هي الصور وPDF فقط (الصوت له مسار /v1/voice المستقل)،
 * و4 مرفقات كحد أقصى، وحجم خام أقصى لكل نوع قبل base64 (3MB صور، 7MB PDF).
 * النوع يُحسم من التواقيع السحرية أولًا لأن الامتداد قد يكون مخادعًا، ويُمنع
 * تكرار الملف نفسه، وأسماء العرض تُنظف ولا تمر في أي مسار إطلاقًا.
 */
class AttachmentPickerModel(
    private val maxAttachments: Int = 4,
    private val sniff: (ByteArray) -> String? = { MediaSupport.sniffMime(it) }
) {
    init {
        require(maxAttachments >= 1) { "الحد الأقصى للمرفقات يجب أن يكون 1 على الأقل." }
    }

    private val picks = ArrayList<PickedAttachment>()

    val current: List<PickedAttachment>
        get() = picks.toList()

    val canAddMore: Boolean
        get() = picks.size < maxAttachments

    fun pick(candidate: AttachmentCandidate): AttachmentPickResult {
        if (picks.size >= maxAttachments) {
            return AttachmentPickResult.Rejected("الحد الأقصى " + maxAttachments + " مرفقات للرسالة الواحدة.")
        }
        if (candidate.sizeBytes <= 0L) {
            return AttachmentPickResult.Rejected("الملف فارغ.")
        }
        val mime = resolveMime(candidate)
            ?: return AttachmentPickResult.Rejected("نوع الملف غير معروف أو غير مدعوم (صور وPDF فقط).")
        if (mime.startsWith("audio/")) {
            return AttachmentPickResult.Rejected("الملفات الصوتية تُرسل من شاشة الرسائل الصوتية.")
        }
        val maxRaw = MediaSupport.maxRawBytesFor(mime)
            ?: return AttachmentPickResult.Rejected("نوع الملف غير مدعوم للرفع.")
        if (candidate.sizeBytes > maxRaw) {
            return AttachmentPickResult.Rejected(
                "حجم الملف أكبر من الحد المسموح (" + MediaSupport.humanBytes(maxRaw) + ")."
            )
        }
        val fileName = sanitizeFileName(candidate.displayName)
        if (fileName.isEmpty()) {
            return AttachmentPickResult.Rejected("اسم الملف غير صالح.")
        }
        val duplicate = picks.any {
            it.fileName == fileName && it.mime == mime && it.sizeBytes == candidate.sizeBytes
        }
        if (duplicate) {
            return AttachmentPickResult.Rejected("هذا الملف مضاف بالفعل إلى الرسالة.")
        }
        val attachment = PickedAttachment(fileName = fileName, mime = mime, sizeBytes = candidate.sizeBytes)
        picks.add(attachment)
        return AttachmentPickResult.Accepted(attachment)
    }

    fun removeAt(index: Int): Boolean {
        if (index < 0 || index >= picks.size) return false
        picks.removeAt(index)
        return true
    }

    fun clear() {
        picks.clear()
    }

    private fun resolveMime(candidate: AttachmentCandidate): String? {
        val sniffed = sniff(candidate.magicBytes)
        if (sniffed != null && CHAT_MIMES.contains(sniffed)) return sniffed
        if (sniffed != null && sniffed.startsWith("audio/")) return sniffed
        val declared = candidate.declaredMime.trim().lowercase()
        if (sniffed == null && CHAT_MIMES.contains(declared)) return declared
        return null
    }

    companion object {
        val CHAT_MIMES = setOf("image/jpeg", "image/png", "image/webp", "application/pdf")

        /** اسم عرض نظيف: أسطر التحكم تُستبدل بمسافة ويُقص عند 80 حرفًا. */
        fun sanitizeFileName(raw: String): String =
            raw.replace(Regex("[\\r\\n\\t]+"), " ").trim().take(80)
    }
}
