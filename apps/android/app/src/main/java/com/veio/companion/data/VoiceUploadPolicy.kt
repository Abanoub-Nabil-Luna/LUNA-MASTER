package com.veio.companion.data

/**
 * سياسة رفع الرسائل الصوتية (النظام 21) — قياس خالص قبل أي شبكة.
 *
 * المرافق يرسل ملفات صوتية للخادم المحلي؛ هذه السياسة تتحقق من الملف
 * قبل الرفع: صيغة مسموحة، مدة وسعة داخل الحدود، وتقسيم المقاطع
 * الطويلة لأجزاء ثابتة — كل ذلك حتميًا وبلا ساعة وبلا I/O.
 */
object VoiceUploadPolicy {

    const val MAX_DURATION_SECONDS = 120
    const val MAX_BYTES = 5L * 1024 * 1024
    const val PART_SECONDS = 30
    val ALLOWED_EXTENSIONS = listOf("m4a", "ogg", "wav", "opus")

    /** خطة رفع جاهزة: اسم آمن + مقاطع (بداية، نهاية) بالثواني. */
    data class UploadPlan(
        val fileName: String,
        val durationSeconds: Int,
        val bytes: Long,
        val parts: List<Pair<Int, Int>>
    )

    fun extensionOf(fileName: String): String {
        val trimmed = fileName.trim()
        val dot = trimmed.lastIndexOf('.')
        if (dot <= 0 || dot == trimmed.length - 1) {
            throw IllegalArgumentException("اسم الملف بلا امتداد صالح: " + trimmed)
        }
        return trimmed.substring(dot + 1).lowercase()
    }

    fun requireSafeName(fileName: String) {
        val trimmed = fileName.trim()
        if (trimmed.isEmpty()) {
            throw IllegalArgumentException("اسم الملف مطلوب")
        }
        if (trimmed.contains('/') || trimmed.contains('\\')) {
            throw IllegalArgumentException("اسم الملف يحمل مسارًا: " + trimmed)
        }
        if (trimmed.contains("..")) {
            throw IllegalArgumentException("اسم الملف فيه تراجع مسار: " + trimmed)
        }
    }

    fun requireAllowedFormat(fileName: String) {
        val extension = extensionOf(fileName)
        if (extension !in ALLOWED_EXTENSIONS) {
            throw IllegalArgumentException("صيغة غير مسموحة: " + extension)
        }
    }

    fun requireWithinLimits(durationSeconds: Int, bytes: Long) {
        if (durationSeconds <= 0) {
            throw IllegalArgumentException("المدة يجب أن تكون موجبة")
        }
        if (durationSeconds > MAX_DURATION_SECONDS) {
            throw IllegalArgumentException("المدة تتجاوز الحد: " + durationSeconds)
        }
        if (bytes <= 0) {
            throw IllegalArgumentException("الحجم يجب أن يكون موجبًا")
        }
        if (bytes > MAX_BYTES) {
            throw IllegalArgumentException("الحجم يتجاوز الحد: " + bytes)
        }
    }

    /** يقسم المدة لأجزاء ثابتة؛ الجزء الأخير يأخذ الباقي كاملًا. */
    fun partBoundaries(durationSeconds: Int, partSeconds: Int = PART_SECONDS): List<Pair<Int, Int>> {
        if (durationSeconds <= 0) {
            throw IllegalArgumentException("المدة يجب أن تكون موجبة")
        }
        if (partSeconds < 5) {
            throw IllegalArgumentException("طول الجزء لا يقل عن 5 ثوانٍ")
        }
        val parts = mutableListOf<Pair<Int, Int>>()
        var start = 0
        while (start < durationSeconds) {
            val end = minOf(start + partSeconds, durationSeconds)
            parts.add(Pair(start, end))
            start = end
        }
        return parts
    }

    /** يبني خطة رفع كاملة متحققًا — يرفض مبكرًا بأسباب عربية صريحة. */
    fun plan(fileName: String, durationSeconds: Int, bytes: Long): UploadPlan {
        requireSafeName(fileName)
        requireAllowedFormat(fileName)
        requireWithinLimits(durationSeconds, bytes)
        return UploadPlan(
            fileName = fileName.trim(),
            durationSeconds = durationSeconds,
            bytes = bytes,
            parts = partBoundaries(durationSeconds)
        )
    }

    /** ملخص نصي حتمي للخطة — للسجل بلا تباين. */
    fun describe(plan: UploadPlan): String {
        val last = plan.parts.lastOrNull()
        val suffix = if (last == null) "0" else last.second.toString()
        return plan.fileName + " " + plan.durationSeconds + "s " + plan.parts.size + " parts to " + suffix
    }
}
