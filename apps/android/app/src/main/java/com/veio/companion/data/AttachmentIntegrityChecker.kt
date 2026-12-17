package com.veio.companion.data

/**
 * فاحص سلامة محلي للمرفقات المستلمة: مقارنة بصمة محسوبة
 * بالبصمة المعلنة، وحجم مطابق، وقرار (سليم/تالف) بسبب عربي.
 */
class AttachmentIntegrityChecker {
    sealed class Result {
        object Ok : Result()
        data class Bad(val reason: String) : Result()
    }

    fun checksum(bytes: ByteArray): String {
        var h = 1125899906842597L
        for (b in bytes) h = 31 * h + b
        return java.lang.Long.toHexString(h).padStart(16, '0')
    }

    fun verify(bytes: ByteArray, expectedChecksum: String, expectedSize: Long): Result {
        if (expectedSize < 0) return Result.Bad("حجم معلن سالب")
        if (bytes.size.toLong() != expectedSize) return Result.Bad("الحجم لا يطابق المعلن")
        val actual = checksum(bytes)
        if (actual != expectedChecksum.lowercase()) return Result.Bad("البصمة لا تطابق — الملف تالف")
        return Result.Ok
    }

    fun describe(result: Result): String = when (result) {
        Result.Ok -> "المرفق سليم"
        is Result.Bad -> result.reason
    }
}
