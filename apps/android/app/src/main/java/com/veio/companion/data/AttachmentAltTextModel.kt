package com.veio.companion.data

/**
 * نص بديل للمرفقات (وصولية): يبني وصفًا قصيرًا للقارئ الصوتي
 * حسب نوع المرفق وأبعاده، بسقف حروف، من دون قراءة محتوى فعلي.
 * مغلق وقابل للاختبار.
 */
class AttachmentAltTextModel(
    private val cap: Int = 90
) {
    init {
        require(cap in 20..200) { "سقف معقول" }
    }

    /** وصف بديل: «صورة 1200×800»، «ملف PDF بحجم 2 ميجابايت»… */
    fun describe(kind: String, detail: String, sizeBytes: Long): String {
        require(kind.isNotBlank()) { "نوع المرفق مطلوب" }
        require(sizeBytes >= 0) { "حجم غير سالب" }
        val human = humanSize(sizeBytes)
        val core = when (kind.lowercase()) {
            "image" -> if (detail.isNotBlank()) "صورة " + detail else "صورة"
            "audio" -> "مقطع صوتي" + if (detail.isNotBlank()) " " + detail else ""
            "video" -> "مقطع مرئي" + if (detail.isNotBlank()) " " + detail else ""
            "pdf", "file" -> "ملف " + (detail.ifBlank { kind })
            else -> "مرفق"
        }
        val full = core + "، الحجم " + human
        return if (full.length > cap) full.take(cap - 1) + "…" else full
    }

    /** تحويل بايت إلى نص مقروء. */
    fun humanSize(bytes: Long): String {
        require(bytes >= 0) { "حجم غير سالب" }
        val kb = 1024.0
        return when {
            bytes < kb -> bytes.toString() + " بايت"
            bytes < kb * kb -> one(bytes / kb) + " كيلوبايت"
            else -> one(bytes / (kb * kb)) + " ميجابايت"
        }
    }

    private fun one(v: Double): String =
        if (v >= 10 || v == Math.floor(v)) v.toInt().toString() else String.format("%.1f", v)

    /** هل الوصف الحالي مقبول أم يحتاج من المستخدم؟ */
    fun needsUserInput(current: String): Boolean =
        current.trim().length < 5
}
