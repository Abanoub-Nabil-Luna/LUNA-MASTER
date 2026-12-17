package com.veio.companion.data

/**
 * نموذج مُرسِّل الشات: يدير مسودة النص + المرفقات المختارة ويقرر جاهزية
 * الإرسال بقرار مغلق (حد النص 4000 مطابق للخادم، حد المرفقات 4، الحجم).
 * JVM خالص — لا وصول شبكة ولا ملفات هنا، فقط قواعد ومواقف.
 */
class ChatComposerModel(
    private val maxTextChars: Int = ChatSessionStore.MAX_TEXT_CHARS,
    private val maxAttachments: Int = 4,
    private val maxSingleRawBytes: Long = 3L * 1024 * 1024, // صورة
    private val maxFileRawBytes: Long = 7L * 1024 * 1024   // ملف
) {
    data class PickedAttachment(
        val displayName: String,
        val mime: String,
        val rawBytes: Long
    )

    data class AttachmentDecision(val accepted: Boolean, val reason: String)

    enum class State { DRAFT, READY, BLOCKED, SENDING }

    private var text: String = ""
    private val attachments = mutableListOf<PickedAttachment>()
    private var state: State = State.DRAFT

    fun currentText(): String = text
    fun currentAttachments(): List<PickedAttachment> = attachments.toList()
    fun currentState(): State = state

    /** يحدّث النص: يقص فورًا عند تجاوز الحد (لا يرفض الكتابة الصامتة). */
    fun setText(value: String) {
        text = if (value.length > maxTextChars) value.take(maxTextChars) else value
        if (state == State.SENDING) return // لا تغيير حالة أثناء الإرسال
        recompute()
    }

    /**
     * قرار قبول مرفق مختار: نوع مغموق، حجم ضمن الحد، عدد ضمن الحد.
     * الأسباب عربية للعرض المباشر.
     */
    fun decideAttachment(a: PickedAttachment): AttachmentDecision {
        val allowedMimes = setOf("image/jpeg", "image/png", "image/webp", "application/pdf")
        if (a.mime !in allowedMimes) {
            return AttachmentDecision(false, "نوع الملف غير مدعوم (" + a.mime + ") — الصور jpeg/png/webp وPDF فقط")
        }
        val isImage = a.mime.startsWith("image/")
        val limit = if (isImage) maxSingleRawBytes else maxFileRawBytes
        if (a.rawBytes > limit) {
            return AttachmentDecision(
                false,
                "الملف أكبر من الحد (" + humanBytes(limit) + "): " + humanBytes(a.rawBytes)
            )
        }
        if (a.rawBytes <= 0) {
            return AttachmentDecision(false, "الملف فارغ")
        }
        if (attachments.size >= maxAttachments) {
            return AttachmentDecision(false, "الحد الأقصى " + maxAttachments + " مرفقات في الرسالة الواحدة")
        }
        return AttachmentDecision(true, "مقبول")
    }

    /** يضيف مرفقًا بعد قرار القبول فقط. يعيد سبب الرفض عند الفشل (null عند النجاح). */
    fun addAttachment(a: PickedAttachment): String? {
        val d = decideAttachment(a)
        if (!d.accepted) return d.reason
        attachments.add(a)
        if (state != State.SENDING) recompute()
        return null
    }

    fun removeAttachment(displayName: String) {
        attachments.removeAll { it.displayName == displayName }
        if (state != State.SENDING) recompute()
    }

    /** جاهزية الإرسال: نص غير فارغ أو مرفق واحد على الأقل. */
    fun canSend(): Boolean = text.isNotBlank() || attachments.isNotEmpty()

    fun markSending(): Boolean {
        if (!canSend() || state == State.SENDING) return false
        state = State.SENDING
        return true
    }

    fun markSentOrFailed() {
        attachments.clear()
        text = ""
        state = State.DRAFT
    }

    /** معاينة محايدة للرسالة القادمة (بلا حقن نص خام في السجل). */
    fun preview(): String {
        val parts = mutableListOf<String>()
        if (text.isNotBlank()) parts.add(truncate(text.replace('\n', ' ').trim(), 40))
        if (attachments.isNotEmpty()) {
            parts.add(attachments.size.toString() + " مرفق" + if (attachments.size > 1) "ات" else "")
        }
        return parts.joinToString(" • ")
    }

    private fun recompute() {
        state = if (canSend()) State.READY else State.DRAFT
    }

    private fun humanBytes(b: Long): String = when {
        b >= 1024L * 1024 -> (b / (1024L * 1024)).toString() + " ميجابايت"
        b >= 1024L -> (b / 1024).toString() + " كيلوبايت"
        else -> b.toString() + " بايت"
    }

    private fun truncate(s: String, max: Int): String =
        if (s.length <= max) s else s.take(max - 1) + "…"
}
