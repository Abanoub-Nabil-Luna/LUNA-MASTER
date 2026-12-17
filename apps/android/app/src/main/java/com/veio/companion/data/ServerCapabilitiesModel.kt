package com.veio.companion.data

/**
 * إمكانات الخادم: عند الاتصال الأول يعلن الخادم ما يدعمه (مسارات
 * اختيارية، حدود) — والعميل يخزنها ويقرر بذكاء بدل الفشل التجريبي.
 * التحليل متسامح: قيم غائبة تعني "غير مدعوم" (fail-closed للخطر).
 */
class ServerCapabilitiesModel {

    data class Capabilities(
        val serverVersion: String,
        val supportsAttachments: Boolean,
        val supportsNotifications: Boolean,
        val supportsPulse: Boolean,
        val maxBodyAttachmentsBytes: Long,
        val rateLimitsPerMinute: Int
    )

    /** كائن بسيط من الخادم: خريطة مفتاح/قيمة (JSON محلل خارجيًا). */
    data class Raw(val fields: Map<String, Any?>)

    /** يفسر الخام — بلا رمي: أي غموض = إمكانية مطفأة. */
    fun parse(raw: Raw): Capabilities {
        fun bool(key: String): Boolean = raw.fields[key] == true
        fun long(key: String): Long = (raw.fields[key] as? Number)?.toLong() ?: 0L
        fun str(key: String): String = (raw.fields[key] as? String)?.take(32) ?: ""
        return Capabilities(
            serverVersion = str("server_version"),
            supportsAttachments = bool("attachments") &&
                long("max_body_attachments_bytes") > 0,
            supportsNotifications = bool("notifications"),
            supportsPulse = bool("pulse"),
            maxBodyAttachmentsBytes = long("max_body_attachments_bytes"),
            rateLimitsPerMinute = (raw.fields["rate_per_minute"] as? Number)?.toInt() ?: 0
        )
    }

    /** هل يمكن خطة رفع الدفعة الآن؟ (الإمكانية + السقف يكفي) */
    fun attachmentsUsable(c: Capabilities, neededBytes: Long): Boolean =
        c.supportsAttachments && neededBytes in 1..c.maxBodyAttachmentsBytes

    /** سطر حالة للعرض. */
    fun line(c: Capabilities): String {
        val parts = mutableListOf<String>()
        parts.add("الخادم " + c.serverVersion.ifBlank { "غير معلن" })
        if (c.supportsAttachments) parts.add("مرفقات: نعم (سقف " + (c.maxBodyAttachmentsBytes / (1024 * 1024)) + " ميجابايت)")
        else parts.add("مرفقات: لا")
        if (c.supportsNotifications) parts.add("إشعارات: نعم") else parts.add("إشعارات: لا")
        if (c.supportsPulse) parts.add("نبضة: نعم") else parts.add("نبضة: لا")
        return parts.joinToString(" • ")
    }
}
