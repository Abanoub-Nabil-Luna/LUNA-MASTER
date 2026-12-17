package com.veio.companion.data

/**
 * فاحص ما قبل الرفع: يجمع كل شروط قبول مرفق في قرار واحد قبل أي
 * بناء حمولة أو اتصال — يمنع العمل المهدور ويشرح الرفض بعربية.
 * JVM خالص.
 */
class UploadPreflightChecker(
    private val maxRawImageBytes: Long = 3L * 1024 * 1024,
    private val maxRawFileBytes: Long = 7L * 1024 * 1024,
    private val maxVoiceB64Bytes: Long = 4L * 1024 * 1024,
    private val maxImages: Int = 4
) {
    data class Check(
        val ok: Boolean,
        val reason: String,
        val requiresCompression: Boolean = false
    )

    private val imageMimes = setOf("image/jpeg", "image/png", "image/webp")
    private val voiceMimes = setOf("audio/ogg", "audio/mp4", "audio/mpeg", "audio/webm")

    /** فحص شامل لمرفق واحد في سياق الدفعة الحالية. */
    fun check(
        mime: String,
        rawBytes: Long,
        currentBatchImages: Int
    ): Check = when {
        mime.isBlank() -> Check(false, "نوع الملف غير معروف")
        mime in voiceMimes && rawBytes > 0 && b64Size(rawBytes) <= maxVoiceB64Bytes ->
            Check(true, "صوتية ضمن الحد")
        mime in imageMimes -> checkImage(mime, rawBytes, currentBatchImages)
        mime == "application/pdf" -> checkFile(rawBytes)
        else -> Check(false, "نوع غير مدعوم: الصور jpeg/png/webp، PDF، أو الصوت")
    }

    private fun checkImage(mime: String, rawBytes: Long, batchImages: Int): Check = when {
        rawBytes <= 0 -> Check(false, "الملف فارغ")
        batchImages >= maxImages -> Check(false, "اكتمل حد الصور (" + maxImages + ") في هذه الرسالة")
        rawBytes > maxRawImageBytes -> Check(
            false,
            "الصورة أكبر من الحد الخام (" + mb(maxRawImageBytes) + ")",
            requiresCompression = false
        )
        rawBytes > maxRawImageBytes / 2 -> Check(
            true,
            "ستضغط قبل الإرسال",
            requiresCompression = true
        )
        else -> Check(true, "مقبولة كما هي")
    }

    private fun checkFile(rawBytes: Long): Check = when {
        rawBytes <= 0 -> Check(false, "الملف فارغ")
        rawBytes > maxRawFileBytes -> Check(false, "الملف أكبر من الحد (" + mb(maxRawFileBytes) + ")")
        else -> Check(true, "مقبول")
    }

    /** حجم base64 المتوقع (4/3 مع تقريب لأعلى بحدود مسامية). */
    fun b64Size(rawBytes: Long): Long = (rawBytes + 2) / 3 * 4

    /** تقدير مجموع الجسم النهائي للدفعة — هل يتجاوز سقف 20MB؟ */
    fun batchBodyEstimateBytes(items: List<Long>): Long {
        var sum = 0L
        for (raw in items) sum += b64Size(raw)
        return sum
    }

    fun batchExceedsServerCap(items: List<Long>): Boolean =
        batchBodyEstimateBytes(items) > AttachmentUploadPipeline.MAX_BATCH_BODY_BYTES

    private fun mb(b: Long): String = (b / (1024L * 1024)).toString() + " ميجابايت"
}
