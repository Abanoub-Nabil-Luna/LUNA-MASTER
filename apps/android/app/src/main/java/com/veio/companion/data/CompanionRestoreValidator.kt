package com.veio.companion.data

/**
 * مدقق نسخة احتياطية للرفيق: بنية نسخة (رأس، بنود، بصمة)
 * والتحقق من الرأس والبصمة قبل الاستيراد. الرفض صريح بسبب.
 */
class CompanionRestoreValidator {
    data class Backup(val version: Int, val createdAtMs: Long, val items: List<String>, val checksum: String)

    sealed class Result {
        object Valid : Result()
        data class Invalid(val reason: String) : Result()
    }

    private val supportedVersions = setOf(1, 2)

    fun computeChecksum(items: List<String>): String {
        var h = 17
        for (s in items) {
            for (c in s) h = (h * 31 + c.code) and 0x7FFFFFFF
        }
        return Integer.toHexString(h).padStart(8, '0')
    }

    fun validate(b: Backup): Result {
        if (b.version !in supportedVersions) return Result.Invalid("إصدار نسخة غير مدعوم: " + b.version)
        if (b.createdAtMs <= 0) return Result.Invalid("زمن إنشاء غير صالح")
        if (b.items.size > 1000) return Result.Invalid("عدد بنود كبير جدًا")
        val expected = computeChecksum(b.items)
        if (expected != b.checksum) return Result.Invalid("بصمة غير مطابقة")
        return Result.Valid
    }
}
