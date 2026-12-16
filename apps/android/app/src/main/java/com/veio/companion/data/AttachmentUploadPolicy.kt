package com.veio.companion.data

/**
 * سياسة رفع مرفقات الشات من رفيق Android إلى الخادم المحلي فقط (نقطة /v1/chat).
 *
 * الحدود هنا مطابقة حرفيًا لحدود الخادم في modules/core/integrations/loky_link.py:
 *   - _IMAGE_MIMES = {"image/jpeg", "image/png", "image/webp", "application/pdf"}
 *   - MAX_IMAGES = 4 مرفقات كحد أقصى لكل رسالة
 *   - MAX_IMAGE_B64 = 4 ميجابايت بعد base64 للصور، MAX_PDF_B64 = 9 ميجابايت لـ PDF
 *
 * الكود هنا JDK خالص (بلا مكتبات JSON خارجية ولا حزم نظام أندرويد) ليصلح لاختبار
 * JVM نقي بنمط EndpointValidatorTest، ويعمل دون جهاز أو محاكي. لا شبكة ولا أسرار.
 */
object AttachmentUploadPolicy {
    /** مسار نقطة الشات المحلية الموجودة أصلًا في الخادم. */
    const val CHAT_PATH = "/v1/chat"

    /** نفس MAX_IMAGES في الخادم. */
    const val MAX_ATTACHMENTS = 4

    /** نفس MAX_IMAGE_B64 في الخادم (عدد أحرف base64). */
    const val MAX_IMAGE_B64_CHARS = 4 * 1024 * 1024

    /** نفس MAX_PDF_B64 في الخادم (عدد أحرف base64). */
    const val MAX_PDF_B64_CHARS = 9 * 1024 * 1024

    /** نفس _IMAGE_MIMES في الخادم. */
    val ALLOWED_MIMES: Set<String> = setOf(
        "image/jpeg",
        "image/png",
        "image/webp",
        "application/pdf"
    )

    /** مسار نقطة الرسائل الصوتية المحلية (مقفولة بنطاق voice:send على الخادم). */
    const val VOICE_PATH = "/v1/voice"

    /** أنواع الصوت المسموحة (مطابقة لـ _VOICE_MIMES في الخادم). */
    val ALLOWED_VOICE_MIMES: Set<String> = setOf(
        "audio/ogg",
        "audio/mp4",
        "audio/mpeg",
        "audio/webm"
    )

    /** نفس MAX_VOICE_B64 في الخادم (عدد أحرف base64). */
    const val MAX_VOICE_B64_CHARS = 4 * 1024 * 1024

    /** أقصى مدة رسالة صوتية بالمللي ثانية (مطابقة للخادم). */
    const val MAX_VOICE_DURATION_MS = 600_000
}

/** مرفق خام من الجهاز: اسم للعرض المحلي فقط + نوع MIME + بايتات الملف. */
class ChatAttachment(val fileName: String, val mime: String, val bytes: ByteArray)

/** دوال التحقق والترميز، منفصلة عن الثوابت ليسهل مراجعة العقد. */
object AttachmentUploadChecks {

    /** مرفق جاهز للإرسال بعد التحقق والترميز. */
    class Prepared(val fileName: String, val mime: String, val base64Data: String)

    /** رفض أسماء تحمل مسارات أو اجتياز مجلدات (دفاع إضافي على الجهاز). */
    fun validateFileName(raw: String) {
        val name = raw.trim()
        require(name.isNotBlank()) { "اسم الملف فارغ." }
        require(!name.contains("/") && !name.contains("\\")) { "اسم الملف يجب ألا يحتوي مسارًا." }
        require(!name.contains("..")) { "اسم الملف غير آمن." }
    }

    /** قبول الأنواع المدعومة في الخادم فقط. */
    fun validateMime(raw: String) {
        val value = raw.trim().lowercase()
        require(value in AttachmentUploadPolicy.ALLOWED_MIMES) {
            "نوع المرفق غير مدعوم (JPEG أو PNG أو WebP أو PDF فقط)."
        }
    }

    /** حد base64 المطابق للخادم حسب النوع. */
    fun base64LimitFor(rawMime: String): Int {
        return if (rawMime.trim().lowercase() == "application/pdf") {
            AttachmentUploadPolicy.MAX_PDF_B64_CHARS
        } else {
            AttachmentUploadPolicy.MAX_IMAGE_B64_CHARS
        }
    }

    /** ترميز البايتات إلى base64 مع فرض حد الحجم نفسه الذي يفرضه الخادم. */
    fun encode(bytes: ByteArray, rawMime: String): String {
        require(bytes.isNotEmpty()) { "المرفق فارغ." }
        val encoded = java.util.Base64.getEncoder().encodeToString(bytes)
        require(encoded.length <= base64LimitFor(rawMime)) { "حجم المرفق أكبر من الحد المسموح." }
        return encoded
    }

    /** تحقق كامل من مرفق واحد وإرجاعه جاهزًا للإرسال. */
    fun prepare(attachment: ChatAttachment): Prepared {
        validateFileName(attachment.fileName)
        validateMime(attachment.mime)
        val mime = attachment.mime.trim().lowercase()
        return Prepared(attachment.fileName.trim(), mime, encode(attachment.bytes, mime))
    }

    /** تحقق من قائمة المرفقات: غير فارغة وبحد أقصى MAX_ATTACHMENTS. */
    fun prepareAll(attachments: List<ChatAttachment>): List<Prepared> {
        require(attachments.isNotEmpty()) { "لا توجد مرفقات." }
        require(attachments.size <= AttachmentUploadPolicy.MAX_ATTACHMENTS) {
            "عدد المرفقات أكبر من الحد المسموح."
        }
        return attachments.map { prepare(it) }
    }

    /** رسالة صوتية جاهزة للإرسال بعد التحقق والترميز. */
    class PreparedVoice(val mime: String, val base64Data: String, val durationMs: Int)

    /** قبول صيغ الصوت المدعومة في الخادم فقط. */
    fun validateVoiceMime(raw: String) {
        val value = raw.trim().lowercase()
        require(value in AttachmentUploadPolicy.ALLOWED_VOICE_MIMES) {
            "صيغة الصوت غير مدعومة (OGG أو M4A أو MP3 أو WebM فقط)."
        }
    }

    /** ترميز بايتات الصوت إلى base64 بحد الخادم نفسه. */
    fun encodeVoice(bytes: ByteArray, rawMime: String): String {
        require(bytes.isNotEmpty()) { "الرسالة الصوتية فارغة." }
        val encoded = java.util.Base64.getEncoder().encodeToString(bytes)
        require(encoded.length <= AttachmentUploadPolicy.MAX_VOICE_B64_CHARS) {
            "الرسالة الصوتية أكبر من الحد المسموح."
        }
        return encoded
    }

    /** تحقق كامل من رسالة صوتية: النوع، الحجم، المدة (القيم غير الصالحة تُصفَّر). */
    fun prepareVoice(rawMime: String, bytes: ByteArray, rawDurationMs: Int): PreparedVoice {
        validateVoiceMime(rawMime)
        val mime = rawMime.trim().lowercase()
        val durationMs = if (rawDurationMs in 0..AttachmentUploadPolicy.MAX_VOICE_DURATION_MS) {
            rawDurationMs
        } else {
            0
        }
        return PreparedVoice(mime, encodeVoice(bytes, mime), durationMs)
    }
}
