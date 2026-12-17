package com.veio.companion.data

import java.util.Base64

/**
 * باني حمولات الرفع (نظام #21).
 *
 * يبني أجسام الرفع المضغوطة (JSON كسلاسل) بمطابقة صارمة لعقد الخادم
 * المحلي في modules/core/integrations/loky_link.py:
 * - الرسائل الصوتية: حقول voice (base64)، duration_ms، mime — وحدود
 *   MAX_VOICE_B64 (4MB بعد الترميز) وMAX_VOICE_MS (10 دقائق).
 * - المرفقات: مصفوفة images بإسم الحقل الذي يستهلكه مسار الشات، وحدود
 *   MAX_IMAGE_B64 لكل عنصر وMAX_IMAGES للعدد.
 * - base64 قياسي (مع padding) بمحاذاة _B64_RE في الخادم (A-Za-z0-9+/=).
 *
 * أي تجاوز → استثناء برسالة عربية قبل أي I/O. لا شبكة هنا إطلاقًا.
 */
class UploadPayloadBuilder(
    val config: Config = Config()
) {
    data class Config(
        /** حد base64 للرسالة الصوتية — مطابق MAX_VOICE_B64 في الخادم. */
        val maxVoiceB64Bytes: Long = 4L * 1024 * 1024,
        /** أقصى مدة صوتية — مطابق MAX_VOICE_MS. */
        val maxVoiceMs: Long = 10 * 60 * 1000L,
        /** حد base64 لكل صورة — مطابق MAX_IMAGE_B64. */
        val maxImageB64Bytes: Long = 4L * 1024 * 1024,
        /** أقصى عدد صور في رسالة شات واحدة — مطابق MAX_IMAGES. */
        val maxImages: Int = 4,
        /** أنواع صوتية مقبولة — مطابق _VOICE_MIMES. */
        val voiceMimes: Set<String> = setOf("audio/ogg", "audio/mp4", "audio/mpeg", "audio/webm"),
        /** أنواع صور/ملفات مقبولة — مطابق _IMAGE_MIMES. */
        val imageMimes: Set<String> = setOf("image/jpeg", "image/png", "image/webp", "application/pdf")
    ) {
        init {
            require(maxVoiceB64Bytes > 0 && maxImageB64Bytes > 0) { "الحدود موجبة" }
            require(maxVoiceMs > 0) { "المدة موجبة" }
            require(maxImages in 1..10) { "عدد الصور بين 1 و 10" }
        }
    }

    /** نتيجة بناء: الجسم الجاهز للإرسال + قياساته للتشخيص. */
    data class Payload(
        val body: String,
        val bodyBytes: Long,
        val kind: Kind
    )

    enum class Kind { VOICE, ATTACHMENTS }

    /** بناء حمولة رسالة صوتية من بايتات خام (تُرمَّز هنا). */
    fun buildVoicePayload(rawBytes: ByteArray, durationMs: Long, mime: String): Payload {
        require(rawBytes.isNotEmpty()) { "الرسالة الصوتية فارغة." }
        val cleanMime = mime.trim().lowercase()
        if (cleanMime !in config.voiceMimes) {
            throw IllegalArgumentException("نوع الصوت غير مدعوم: " + cleanMime)
        }
        if (durationMs <= 0 || durationMs > config.maxVoiceMs) {
            throw IllegalArgumentException("مدة الرسالة الصوتية خارج 1..10 دقائق.")
        }
        val encoded = Base64.getEncoder().encodeToString(rawBytes)
        val encodedBytes = encoded.length.toLong()
        if (encodedBytes > config.maxVoiceB64Bytes) {
            throw IllegalArgumentException("الرسالة الصوتية أكبر من حد base64 (4 ميجابايت).")
        }
        val body = json(
            listOf(
                "voice" to quote(encoded),
                "duration_ms" to durationMs.toString(),
                "mime" to quote(cleanMime)
            )
        )
        return Payload(body, body.length.toLong(), Kind.VOICE)
    }

    /** بناء حمولة مرفقات شات (صور/PDF) من عناصر مرمزة مسبقًا أو خامات. */
    fun buildAttachmentsPayload(items: List<AttachmentInput>): Payload {
        if (items.isEmpty()) throw IllegalArgumentException("لا توجد مرفقات للرفع.")
        if (items.size > config.maxImages) {
            throw IllegalArgumentException("أقصى عدد مرفقات في رسالة واحدة " + config.maxImages + ".")
        }
        val encodedItems = items.map { item ->
            val cleanMime = item.mime.trim().lowercase()
            if (cleanMime !in config.imageMimes) {
                throw IllegalArgumentException("نوع مرفق غير مدعوم: " + cleanMime)
            }
            val encoded = Base64.getEncoder().encodeToString(item.rawBytes)
            if (encoded.length.toLong() > config.maxImageB64Bytes) {
                throw IllegalArgumentException("مرفق أكبر من حد base64 لكل عنصر (4 ميجابايت).")
            }
            quote(encoded)
        }
        val body = json(listOf("images" to ("[" + encodedItems.joinToString(",") + "]")))
        return Payload(body, body.length.toLong(), Kind.ATTACHMENTS)
    }

    /** مدخل مرفق خام (يُرمَّز عند البناء). */
    data class AttachmentInput(val rawBytes: ByteArray, val mime: String) {
        init {
            require(rawBytes.isNotEmpty()) { "المرفق فارغ." }
        }

        override fun equals(other: Any?): Boolean =
            other is AttachmentInput && rawBytes.contentEquals(other.rawBytes) && mime == other.mime

        override fun hashCode(): Int = rawBytes.contentHashCode() * 31 + mime.hashCode()
    }

    // ---------- مُسلسل JSON يدوي محصور ----------

    private fun json(pairs: List<Pair<String, String>>): String =
        "{" + pairs.joinToString(",") { (k, v) -> quote(k) + ":" + v } + "}"

    private fun quote(text: String): String {
        val sb = StringBuilder(text.length + 2)
        sb.append('"')
        for (ch in text) {
            when (ch) {
                '"' -> { sb.append('\\'); sb.append('"') }
                '\\' -> { sb.append('\\'); sb.append('\\') }
                '\n' -> { sb.append('\\'); sb.append('n') }
                '\r' -> { sb.append('\\'); sb.append('r') }
                '\t' -> { sb.append('\\'); sb.append('t') }
                else -> if (ch < ' ') {
                    sb.append('\\').append('u')
                        .append(String.format("%04x", ch.code))
                } else {
                    sb.append(ch)
                }
            }
        }
        sb.append('"')
        return sb.toString()
    }
}
